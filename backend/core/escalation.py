"""
core/escalation.py
──────────────────
Escalation decision engine.

A conversation is escalated to a human agent when ANY of these triggers fires:

  1. Customer explicitly requests a human agent (intent = escalation_request)
  2. Sentiment is 'very_negative' (extremely angry / threatening)
  3. The bot has failed to confidently answer MAX_ATTEMPTS times IN A ROW

IMPORTANT: We deliberately do NOT escalate on low confidence alone on the first
attempt. Doing so caused every first message to escalate. Instead, each
low-confidence response increments a 'failed_attempts' counter. Only after
that counter hits the company's max threshold do we escalate. This gives the
bot multiple tries to help before handing off.
"""
import logging

logger = logging.getLogger(__name__)

ALWAYS_ESCALATE_INTENTS = {"escalation_request"}


class EscalationEngine:

    def should_escalate(
        self,
        intent: str,
        intent_confidence: float,
        sentiment: str,
        failed_attempts: int,
        company_threshold: float,
        company_max_attempts: int,
    ) -> tuple[bool, str]:
        """
        Evaluate escalation conditions in priority order.

        Returns (should_escalate: bool, reason: str)
        """
        # 1. Customer explicitly asked for a human
        if intent in ALWAYS_ESCALATE_INTENTS:
            reason = "Customer explicitly requested a human agent."
            logger.info(f"Escalating: {reason}")
            return True, reason

        # 2. Extremely negative sentiment (very angry / threatening)
        if sentiment == "very_negative":
            reason = "Customer sentiment indicates extreme frustration requiring human intervention."
            logger.info(f"Escalating: {reason}")
            return True, reason

        # 3. Bot has consecutively failed to give confident answers too many times.
        #    Low confidence alone on a SINGLE message does NOT escalate —
        #    it just increments the counter in chat.py.
        if failed_attempts >= company_max_attempts:
            reason = (
                f"The bot was unable to confidently answer after "
                f"{failed_attempts} consecutive attempts. Connecting you with a human."
            )
            logger.info(f"Escalating: {reason}")
            return True, reason

        return False, ""

    def get_escalation_response(
        self,
        reason: str,
        escalation_message: str,
        escalation_email: str | None,
    ) -> str:
        """Build the message shown to the customer when escalating."""
        response = escalation_message
        if escalation_email:
            response += (
                f"\n\nYou can also reach our support team directly at "
                f"**{escalation_email}**."
            )
        return response


escalation_engine = EscalationEngine()

