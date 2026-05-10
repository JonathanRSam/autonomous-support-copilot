"""
core/llm.py
───────────
Groq API client.

Two models:
  GROQ_MODEL      – large model (70B) for generating full responses
  GROQ_FAST_MODEL – small model (8B) for rapid intent/sentiment classification

The generate_response prompt is engineered to:
  - Stay on-brand (company name + bot persona)
  - Use retrieved knowledge-base context when available
  - Fall back to general LLM knowledge when the KB has nothing relevant
  - Never hallucinate company-specific facts it doesn't know
  - Keep responses concise (2-5 sentences) unless the question needs more
"""
import json
import logging
from groq import Groq
from config import settings

logger = logging.getLogger(__name__)


class LLMClient:
    def __init__(self):
        self.client = Groq(api_key=settings.GROQ_API_KEY)
        self.model = settings.GROQ_MODEL
        self.fast_model = settings.GROQ_FAST_MODEL

    # ── Core completion ───────────────────────────────────────────────────────

    def chat(
        self,
        messages: list[dict],
        system_prompt: str = "",
        temperature: float = 0.35,
        max_tokens: int = 1024,
        use_fast_model: bool = False,
    ) -> str:
        formatted = []
        if system_prompt:
            formatted.append({"role": "system", "content": system_prompt})
        formatted.extend(messages)
        model = self.fast_model if use_fast_model else self.model
        try:
            resp = self.client.chat.completions.create(
                model=model,
                messages=formatted,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return resp.choices[0].message.content
        except Exception as e:
            logger.error(f"Groq API error: {e}")
            raise

    # ── Intent + sentiment classification ─────────────────────────────────────

    def classify_message(self, message: str, company_context: str = "") -> dict:
        """
        Classify intent AND sentiment in one call using the fast model.
        Returns a dict with: intent, confidence (0.0-1.0), sentiment, reasoning.
        """
        system = (
            "You are an NLP classifier for a customer support system. "
            "Classify the customer message and respond ONLY with a valid JSON object. "
            "No markdown, no explanation, no extra text — ONLY the JSON.\n\n"
            "JSON format:\n"
            '{"intent": "<intent>", "confidence": <float>, "sentiment": "<sentiment>", "reasoning": "<one sentence>"}\n\n'
            "Intent options: billing | technical_support | account_management | "
            "general_inquiry | complaint | feature_request | escalation_request\n\n"
            "Sentiment options: positive | neutral | negative | very_negative\n\n"
            "Rules:\n"
            "- escalation_request: customer explicitly asks for human/agent/manager\n"
            "- very_negative: profanity, threats, extreme anger\n"
            "- confidence: how certain you are about the intent (0.0 = not sure, 1.0 = certain)\n"
            "- For clear, unambiguous messages set confidence >= 0.75\n"
            "- Respond with ONLY the JSON object on a single line."
        )
        user_content = f"Company context: {company_context}\n\nCustomer message: {message}"

        try:
            resp = self.client.chat.completions.create(
                model=self.fast_model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user_content},
                ],
                temperature=0.0,
                max_tokens=200,
            )
            raw = resp.choices[0].message.content.strip()

            # Strip markdown code fences if model adds them
            if "```" in raw:
                parts = raw.split("```")
                for part in parts:
                    part = part.strip()
                    if part.startswith("json"):
                        part = part[4:].strip()
                    if part.startswith("{"):
                        raw = part
                        break

            # Extract JSON object if there's surrounding text
            start = raw.find("{")
            end = raw.rfind("}") + 1
            if start >= 0 and end > start:
                raw = raw[start:end]

            result = json.loads(raw)

            # Validate required fields
            if "intent" not in result or "confidence" not in result:
                raise ValueError(f"Missing required fields: {result}")

            # Ensure confidence is a proper float
            result["confidence"] = float(result["confidence"])
            result.setdefault("sentiment", "neutral")
            result.setdefault("reasoning", "")
            return result

        except (json.JSONDecodeError, ValueError, KeyError) as e:
            logger.warning(f"Classification JSON parse failed ({e}), using keyword fallback")
            return {
                "intent": "general_inquiry",
                "confidence": 0.65,
                "sentiment": "neutral",
                "reasoning": "JSON parse fallback",
            }
        except Exception as e:
            logger.error(f"Classification API error: {e}")
            return {
                "intent": "general_inquiry",
                "confidence": 0.65,
                "sentiment": "neutral",
                "reasoning": "API error fallback",
            }

    # ── RAG-augmented response generation ─────────────────────────────────────

    def generate_response(
        self,
        user_message: str,
        context_chunks: list[dict],
        conversation_history: list[dict],
        company_name: str,
        bot_name: str,
        bot_personality: str,
        intent: str,
    ) -> str:
        """
        Generate a support response using retrieved KB context + conversation history.

        If no KB context is available, the LLM still answers using its general
        training knowledge — it just notes when it's unsure about company-specific
        details and offers to escalate.
        """
        # Build context block
        if context_chunks:
            context_parts = []
            for c in context_chunks:
                src = c["metadata"].get("filename", "Knowledge Base")
                context_parts.append(f"[Source: {src}]\n{c['text']}")
            context_block = "\n\n---\n\n".join(context_parts)
        else:
            context_block = (
                "No specific knowledge base articles matched this query. "
                "Answer using your general knowledge, but be honest if you are "
                "unsure about company-specific details and offer to escalate."
            )

        # Build conversation history (last 6 turns)
        history_lines = []
        for msg in conversation_history[-6:]:
            label = "Customer" if msg["role"] == "user" else bot_name
            history_lines.append(f"{label}: {msg['content']}")
        history_block = "\n".join(history_lines) if history_lines else "This is the first message."

        system_prompt = f"""You are {bot_name}, the AI customer support assistant for {company_name}.

PERSONALITY & TONE:
{bot_personality}

RESPONSE GUIDELINES:
- Be concise: 2–4 sentences for simple questions, more detail only when genuinely needed
- Be specific: give actionable steps, not vague advice
- Be empathetic: if the customer is frustrated, acknowledge it before solving
- Current intent detected: {intent.replace("_", " ").title()}
- If knowledge base context is provided, prioritise it over general knowledge
- If you genuinely don't know something company-specific, say so honestly and offer to connect them with the support team — but do NOT refuse to answer general questions
- Do NOT mention that you are an AI, do NOT reference "Groq", "LLaMA", or any model names
- Do NOT say "I don't have access to real-time information" — just answer helpfully

KNOWLEDGE BASE CONTEXT:
{context_block}

RECENT CONVERSATION:
{history_block}

Now respond to the customer's latest message helpfully and naturally."""

        return self.chat(
            messages=[{"role": "user", "content": user_message}],
            system_prompt=system_prompt,
            temperature=0.35,
            max_tokens=700,
        )


llm_client = LLMClient()
