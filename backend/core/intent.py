"""
core/intent.py
──────────────
Intent detection module.

Primary  : LLM-based zero-shot classification via Groq (fast model).
Fallback : Rule-based keyword matching used when the LLM call fails.

Having a deterministic fallback means the pipeline never silently breaks —
even if the API is rate-limited or the model returns malformed JSON, the
customer still gets a routed response instead of an error.

Intent taxonomy
───────────────
billing            – payments, invoices, subscriptions, refunds, pricing
technical_support  – bugs, errors, performance, integrations, how-to
account_management – login, password, profile, permissions, 2FA
general_inquiry    – product info, feature questions, availability
complaint          – expressing dissatisfaction, frustration, bad experience
feature_request    – requesting new functionality, improvements
escalation_request – explicitly asking for a human agent / manager
"""
import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Keyword rules – fallback when LLM classification is unavailable
# ─────────────────────────────────────────────────────────────────────────────

_KEYWORD_RULES: list[tuple[str, list[str]]] = [
    ("escalation_request", [
        "human", "agent", "person", "manager", "supervisor", "representative",
        "talk to someone", "speak to", "real person", "not a bot",
    ]),
    ("billing", [
        "invoice", "charge", "payment", "subscription", "refund", "billing",
        "credit card", "charged", "price", "pricing", "cost", "plan", "tier",
        "upgrade", "downgrade", "cancel", "receipt", "transaction", "paid",
    ]),
    ("technical_support", [
        "error", "bug", "crash", "broken", "not working", "can't", "cannot",
        "issue", "problem", "failed", "failure", "slow", "timeout", "integrate",
        "api", "webhook", "403", "404", "500", "exception", "debug", "how to",
        "how do i", "configure", "setup", "install",
    ]),
    ("account_management", [
        "login", "log in", "password", "reset", "forgot", "locked out",
        "account", "profile", "email", "username", "2fa", "two factor",
        "permission", "access", "sign in", "sign up", "register",
    ]),
    ("complaint", [
        "unacceptable", "terrible", "horrible", "awful", "disgusting",
        "disappointed", "frustrating", "ridiculous", "outrageous", "worst",
        "useless", "waste", "scam", "fraud", "angry", "furious", "hate",
        "never again", "lawsuit",
    ]),
    ("feature_request", [
        "feature", "add", "would be nice", "wish", "suggestion", "suggest",
        "request", "roadmap", "when will", "can you add", "please add",
        "would love", "missing", "lacks",
    ]),
    ("general_inquiry", [
        "what is", "what are", "how does", "tell me about", "explain",
        "information", "details", "learn", "know", "understand",
    ]),
]


def _keyword_classify(message: str) -> dict:
    """
    Deterministic keyword-based classifier.
    Returns the first matching intent or 'general_inquiry' as default.
    Confidence is always 0.5 (medium) to signal uncertainty.
    """
    text = message.lower()
    for intent, keywords in _KEYWORD_RULES:
        if any(kw in text for kw in keywords):
            return {
                "intent": intent,
                "confidence": 0.5,
                "sentiment": "neutral",
                "reasoning": f"Keyword match for '{intent}'",
            }
    return {
        "intent": "general_inquiry",
        "confidence": 0.4,
        "sentiment": "neutral",
        "reasoning": "No keyword match – defaulted to general_inquiry",
    }


# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────

def classify_with_fallback(
    message: str,
    llm_classify_fn,
    company_context: str = "",
) -> dict:
    """
    Classify a message, falling back to keyword matching on any failure.

    Parameters
    ----------
    message         : customer's raw message
    llm_classify_fn : callable – the LLM client's classify_message method
    company_context : brief company description for context-aware classification

    Returns
    -------
    {
        "intent"    : str,
        "confidence": float,
        "sentiment" : str,
        "reasoning" : str,
        "method"    : "llm" | "keyword_fallback"
    }
    """
    try:
        result = llm_classify_fn(message, company_context)
        # Validate the result has required fields
        if not result.get("intent") or result.get("confidence") is None:
            raise ValueError("Incomplete classification result")
        result["method"] = "llm"
        return result
    except Exception as e:
        logger.warning(f"LLM classification failed, using keyword fallback: {e}")
        fallback = _keyword_classify(message)
        fallback["method"] = "keyword_fallback"
        return fallback


def get_intent_label(intent: str) -> str:
    """Human-readable label for an intent code."""
    labels = {
        "billing":            "Billing & Payments",
        "technical_support":  "Technical Support",
        "account_management": "Account Management",
        "general_inquiry":    "General Inquiry",
        "complaint":          "Complaint",
        "feature_request":    "Feature Request",
        "escalation_request": "Escalation Request",
    }
    return labels.get(intent, intent.replace("_", " ").title())


def is_high_risk_message(intent: str, sentiment: str) -> bool:
    """
    Returns True for messages that carry legal/regulatory risk
    and should get extra-careful handling regardless of confidence.
    """
    high_risk_intents = {"complaint", "escalation_request"}
    high_risk_sentiments = {"very_negative"}
    return intent in high_risk_intents or sentiment in high_risk_sentiments
