"""
seed_data.py
────────────
Creates demo company + indexes sample knowledge base.

Demo login: admin@techflow.com / demo1234
Chat widget: http://localhost:5173/?company_id=1
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from db.database import SessionLocal, engine, Base
from db.models import Company, Document
from utils.auth import hash_password
from utils.document_processor import process_document
from core.rag import rag_pipeline
import uuid
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

SAMPLE_FAQ = """
# TechFlow SaaS – Customer Support Knowledge Base

## Billing & Subscriptions

### How do I upgrade my plan?
To upgrade, go to Settings → Billing → Change Plan. Select your desired tier and confirm. Upgrades take effect immediately and charges are prorated for the remaining billing period.

### How do I cancel my subscription?
Cancel at any time from Settings → Billing → Cancel Subscription. Your account stays active until the end of the current billing period. You will not be charged again after cancellation.

### I was charged incorrectly. How do I get a refund?
Contact billing@techflow.com with your invoice number and a description of the issue. Our billing team reviews all requests within 2 business days and issues refunds within 5–10 business days if the charge was an error.

### What payment methods do you accept?
We accept Visa, Mastercard, Amex, Discover, PayPal, and ACH bank transfers (annual plans). All payments are processed securely via Stripe.

### How do I download my invoices?
Go to Settings → Billing → Invoice History. All invoices are available as PDFs. They are also automatically emailed to the billing contact after each charge.

### What happens if my payment fails?
We retry 3 times over 7 days. You receive email notifications each time. If unresolved after 7 days, your account downgrades to the free tier. Your data is retained for 30 days.

---

## Technical Support

### The dashboard is not loading. What should I do?
Try a hard refresh (Ctrl+Shift+R on Windows, Cmd+Shift+R on Mac). If that fails, clear your browser cache, try a different browser, or check status.techflow.com. Share browser console errors with support@techflow.com if the issue persists.

### How do I integrate TechFlow with Slack?
Go to Integrations → Slack → Connect. Authorize TechFlow on Slack's OAuth page. Configure which events trigger notifications from the integration settings panel.

### How do I connect to the API?
Your API key is in Settings → Developer → API Keys. Use it as: Authorization: Bearer YOUR_API_KEY. Full documentation is at docs.techflow.com/api. Rate limits: 1,000/hour (Starter), 10,000/hour (Pro), unlimited (Enterprise).

### My API requests are returning 401 errors.
A 401 means your API key is invalid or expired. Verify it in the Authorization header. If you recently rotated the key, ensure you are using the new one. Regenerate in Settings → Developer → Rotate Key.

### How do I export my data?
Go to Settings → Data Management → Export. Export as CSV or JSON. Large exports are emailed when ready (usually within 30 minutes). Exports are retained for 24 hours.

### Does TechFlow support SSO / SAML?
Yes, SAML 2.0 and OAuth 2.0 (Google, Microsoft) are available on Enterprise plans. Configure in Settings → Security → Single Sign-On.

### What are your uptime SLAs?
99.9% uptime on Pro, 99.99% on Enterprise. Check status.techflow.com for real-time status. Submit SLA breach claims within 30 days to billing@techflow.com for service credits.

---

## Account Management

### How do I reset my password?
On the login page, click Forgot Password. Enter your email for a reset link (valid 1 hour). Check your spam folder if you don't receive it within 5 minutes.

### How do I add team members?
Go to Settings → Team → Invite Members. Enter their emails and assign roles (Admin, Editor, Viewer). Invitations expire after 72 hours. Limits: 5 (Starter), 25 (Pro), unlimited (Enterprise).

### How do I change the primary account email?
Settings → Profile → Change Email. Verify the new address before the change takes effect. The old email will also receive a security notification.

### My account is locked. How do I unlock it?
Accounts lock after 10 failed login attempts for 30 minutes. Click Unlock in the lock notification email, or contact support@techflow.com with your account email for immediate access.

### How do I delete my account?
Settings → Account → Delete Account. This is irreversible. All data is permanently deleted within 30 days. Cancel your subscription first to avoid further charges.

---

## Features & Plans

### What is the difference between the Starter, Pro, and Enterprise plans?
Starter ($29/mo): 5 users, 10GB storage, community support, standard integrations.
Pro ($99/mo): 25 users, 100GB storage, priority email support, all integrations, OAuth SSO, API access.
Enterprise (custom): Unlimited users/storage, dedicated support, SAML SSO, SLA guarantees, custom contracts.

### Do you offer a free trial?
Yes. All new accounts start with a 14-day free Pro trial — no credit card required. After the trial, choose any plan or continue on the free Starter tier.

### Is my data secure?
Yes. Data is encrypted at rest (AES-256) and in transit (TLS 1.3). We are SOC 2 Type II certified and GDPR compliant. Storage is on AWS us-east-1 (and eu-west-1 for EU customers).

### Can I use TechFlow offline?
TechFlow requires an internet connection. Our iOS and Android apps cache data for offline viewing but editing requires connectivity.

### How do I contact support?
Email support@techflow.com or use this chat widget. Pro and Enterprise customers also have access to priority phone support. Response times: 24 hours (Starter), 4 hours (Pro), 1 hour (Enterprise).
"""


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        existing = db.query(Company).filter_by(email="admin@techflow.com").first()
        if existing:
            logger.info("Demo company already exists — skipping seed.")
            db.close()
            return existing.id

        logger.info("Creating demo company: TechFlow SaaS…")
        company = Company(
            name="TechFlow SaaS",
            email="admin@techflow.com",
            hashed_password=hash_password("demo1234"),
            bot_name="Aria",
            bot_personality=(
                "You are Aria, TechFlow's friendly and knowledgeable support assistant. "
                "Speak clearly and professionally. Always give specific, actionable steps. "
                "Acknowledge customer frustration with empathy before jumping to solutions. "
                "When you don't know something, say so honestly and offer to escalate."
            ),
            primary_color="#6366F1",
            welcome_message="Hi! I'm Aria, TechFlow's support assistant 👋 How can I help you today?",
            escalation_email="support@techflow.com",
            escalation_threshold=0.30,
            max_failed_attempts=3,
            escalation_message=(
                "I'm connecting you with a human support agent who can better assist you. "
                "Please expect a response within 1 business day."
            ),
        )
        db.add(company)
        db.commit()
        db.refresh(company)
        company_id = company.id
        logger.info(f"Company created with ID: {company_id}")

        # Process FAQ into chunks and index in ChromaDB
        logger.info("Processing knowledge base…")
        doc_id = str(uuid.uuid4())
        chunks = process_document(
            file_bytes=SAMPLE_FAQ.encode("utf-8"),
            filename="TechFlow_FAQ.txt",
            document_id=doc_id,
            chunk_size=800,
            chunk_overlap=80,
        )

        added = rag_pipeline.add_chunks(company_id=company_id, chunks=chunks)

        doc_record = Document(
            company_id=company_id,
            filename="TechFlow_FAQ.txt",
            file_type="txt",
            chunk_count=added,
            status="ready",
        )
        db.add(doc_record)
        db.commit()

        logger.info("=" * 60)
        logger.info("✅  Seed complete!")
        logger.info(f"    Company    : TechFlow SaaS (ID: {company_id})")
        logger.info("    Admin login: admin@techflow.com / demo1234")
        logger.info(f"    KB chunks  : {added} indexed")
        logger.info(f"    Chat widget: http://localhost:5173/?company_id={company_id}")
        logger.info("=" * 60)
        return company_id

    except Exception as e:
        logger.error(f"Seed failed: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
