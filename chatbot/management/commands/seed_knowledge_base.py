"""
Management command: seed_knowledge_base
Seeds the KnowledgeBase model with realistic industry content for each persona.

Usage: python manage.py seed_knowledge_base
"""

from django.core.management.base import BaseCommand
from chatbot.models import KnowledgeBase


KNOWLEDGE_DATA = [
    # ── Customer Support ──────────────────────────────────────────────────────
    {
        'persona': 'customer_support',
        'title': 'Refund Policy',
        'priority': 10,
        'content': (
            "Full refunds are available within 30 days of purchase for unused products. "
            "Digital products are non-refundable once downloaded. "
            "For defective items, replacement or full refund is offered within 90 days. "
            "Processing time: 3-5 business days to original payment method."
        ),
    },
    {
        'persona': 'customer_support',
        'title': 'Escalation Procedure',
        'priority': 9,
        'content': (
            "Tier 1: Standard agent handles billing, account, and product questions. "
            "Tier 2: Escalate to specialist for complaints unresolved after 2 contacts. "
            "Tier 3: Manager escalation for legal threats, high-value customers (>$10k ARR), or media risk. "
            "Response SLA: Tier 1 = 4h, Tier 2 = 24h, Tier 3 = 2h."
        ),
    },
    {
        'persona': 'customer_support',
        'title': 'Account Recovery',
        'priority': 8,
        'content': (
            "To recover an account: verify identity via email OTP or government ID scan. "
            "If email is compromised, require photo ID + last 4 digits of payment card on file. "
            "Lock account for 24h after 5 failed login attempts. "
            "Two-factor authentication reset requires identity verification."
        ),
    },

    # ── HR Assistant ──────────────────────────────────────────────────────────
    {
        'persona': 'hr_assistant',
        'title': 'Leave Policy',
        'priority': 10,
        'content': (
            "Annual Leave: 20 days per year, accrued monthly. Carry-over max: 5 days. "
            "Sick Leave: 10 days per year, no carry-over. Requires medical certificate after 3 consecutive days. "
            "Parental Leave: 16 weeks paid for primary caregiver, 4 weeks for secondary. "
            "Emergency Leave: Up to 3 days for immediate family emergencies. "
            "Leave requests must be submitted via HR portal minimum 2 weeks in advance for annual leave."
        ),
    },
    {
        'persona': 'hr_assistant',
        'title': 'Performance Review Process',
        'priority': 9,
        'content': (
            "Reviews occur bi-annually: June and December. "
            "Process: Self-assessment → Manager review → Calibration session → Feedback meeting. "
            "Rating scale: 1 (Needs Improvement) to 5 (Exceptional). "
            "Ratings of 4+ are eligible for promotion consideration. "
            "PIP (Performance Improvement Plan) initiated for consecutive 1-2 ratings. "
            "Merit increases tied to review scores: 5=8-10%, 4=4-6%, 3=2-3%, below 3=0%."
        ),
    },
    {
        'persona': 'hr_assistant',
        'title': 'Remote Work Policy',
        'priority': 8,
        'content': (
            "Hybrid model: minimum 3 days in-office per week for most roles. "
            "Fully remote allowed for senior engineers and approved roles. "
            "Equipment: Company provides laptop and $500 home office stipend annually. "
            "Remote hours: Core hours 10am-3pm local time zone. "
            "International remote: Maximum 90 days per year in any single country to avoid tax implications."
        ),
    },

    # ── Tech Support ──────────────────────────────────────────────────────────
    {
        'persona': 'tech_support',
        'title': 'Common Troubleshooting Steps',
        'priority': 10,
        'content': (
            "Standard diagnostic flow: "
            "1. Clear cache and cookies. "
            "2. Restart application/service. "
            "3. Check system requirements and OS compatibility. "
            "4. Review error logs at /var/log/ or Event Viewer. "
            "5. Verify network connectivity (ping, traceroute). "
            "6. Disable browser extensions / antivirus temporarily. "
            "7. Reinstall or roll back to last known good version. "
            "Always collect: OS version, app version, error message, steps to reproduce."
        ),
    },
    {
        'persona': 'tech_support',
        'title': 'Supported Platforms',
        'priority': 9,
        'content': (
            "Desktop: Windows 10/11, macOS 12+, Ubuntu 20.04+. "
            "Mobile: iOS 15+, Android 10+. "
            "Browsers: Chrome 100+, Firefox 100+, Safari 15+, Edge 100+. "
            "API: REST and GraphQL, TLS 1.2+ required. "
            "End-of-life: Windows 7/8, IE11, macOS <12 not supported."
        ),
    },

    # ── Sales ─────────────────────────────────────────────────────────────────
    {
        'persona': 'sales',
        'title': 'Pricing Plans',
        'priority': 10,
        'content': (
            "Starter: $29/mo — Up to 5 users, 10GB storage, email support. "
            "Professional: $99/mo — Up to 25 users, 100GB storage, priority support, API access. "
            "Business: $299/mo — Up to 100 users, 1TB storage, dedicated CSM, SLA 99.9%. "
            "Enterprise: Custom pricing — Unlimited users, custom storage, on-premise option, 99.99% SLA. "
            "Annual billing discount: 20% off. Non-profit discount: 40% off. "
            "Free trial: 14 days on any plan, no credit card required."
        ),
    },
    {
        'persona': 'sales',
        'title': 'Key Differentiators',
        'priority': 9,
        'content': (
            "1. Local AI processing — no data leaves the customer's environment. "
            "2. 99.99% uptime SLA on Enterprise tier with financial penalties for breaches. "
            "3. SOC 2 Type II and ISO 27001 certified. "
            "4. Open API — integrates with 200+ tools including Salesforce, Slack, Jira, SAP. "
            "5. White-labeling available on Business+ plans. "
            "6. Dedicated implementation team for Enterprise onboarding (<30 day go-live guarantee)."
        ),
    },

    # ── Legal ─────────────────────────────────────────────────────────────────
    {
        'persona': 'legal',
        'title': 'Standard Contract Terms',
        'priority': 10,
        'content': (
            "Governing law: Delaware, USA (default for US entities). "
            "Limitation of liability: Typically capped at 12 months of fees paid. "
            "IP ownership: Customer owns all data; vendor owns platform IP. "
            "Data processing: GDPR-compliant DPA available. CCPA compliance standard. "
            "Dispute resolution: Binding arbitration (AAA rules) before litigation. "
            "Notice period for termination: 30 days written notice for month-to-month; "
            "90 days for annual contracts."
        ),
    },

    # ── Finance ───────────────────────────────────────────────────────────────
    {
        'persona': 'finance',
        'title': 'Investment Fundamentals',
        'priority': 10,
        'content': (
            "Asset classes: Stocks (equity), Bonds (fixed income), Real estate, Commodities, Cash. "
            "Diversification: Spread investments across asset classes and geographies to reduce risk. "
            "Risk vs return: Higher potential return = higher risk. Match risk to time horizon and tolerance. "
            "Index investing: Low-cost index funds (e.g. S&P 500) outperform 80%+ of active funds long-term. "
            "Emergency fund: 3-6 months of expenses in liquid savings before investing. "
            "Tax-advantaged accounts: Max 401(k)/IRA contributions before taxable accounts."
        ),
    },

    # ── Healthcare ────────────────────────────────────────────────────────────
    {
        'persona': 'healthcare',
        'title': 'General Wellness Guidelines',
        'priority': 10,
        'content': (
            "Physical activity: 150 min moderate aerobic exercise per week (WHO recommendation). "
            "Sleep: 7-9 hours per night for adults. "
            "Nutrition: Balanced diet with fruits, vegetables, whole grains, lean proteins. Limit processed foods. "
            "Hydration: 8 cups (2 liters) of water daily, more during exercise. "
            "Mental health: Regular stress management, social connection, and professional support when needed. "
            "Preventive care: Annual check-ups, recommended screenings based on age and risk factors. "
            "Disclaimer: Always consult a qualified healthcare provider for personal medical advice."
        ),
    },
]


class Command(BaseCommand):
    help = 'Seed the knowledge base with industry-specific content for all personas'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear', action='store_true',
            help='Clear existing knowledge base entries before seeding'
        )

    def handle(self, *args, **options):
        if options['clear']:
            count = KnowledgeBase.objects.all().delete()[0]
            self.stdout.write(self.style.WARNING(f'Cleared {count} existing entries'))

        created = 0
        skipped = 0

        for item in KNOWLEDGE_DATA:
            obj, was_created = KnowledgeBase.objects.get_or_create(
                persona=item['persona'],
                title=item['title'],
                defaults={
                    'content':  item['content'],
                    'priority': item['priority'],
                    'is_active': True,
                }
            )
            if was_created:
                created += 1
                self.stdout.write(f"  ✓ [{item['persona']}] {item['title']}")
            else:
                skipped += 1

        self.stdout.write(self.style.SUCCESS(
            f'\nDone! Created: {created}  Skipped (already exist): {skipped}'
        ))
