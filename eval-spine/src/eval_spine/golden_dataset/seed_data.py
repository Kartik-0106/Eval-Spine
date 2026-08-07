"""
Golden Dataset — curated reference customer support conversations.

Each record contains the customer's message, the correct intent label, an
ideal agent reply, and the expected structured output the agent should
extract/produce (e.g. routing tags, entities, required actions). This is the
ground truth the Evaluation Engine measures the agent against.

35 examples spanning common support categories: billing, refunds, shipping,
account access, technical issues, cancellations, product questions,
complaints, and feature requests, at varying difficulty levels.
"""
from __future__ import annotations

from eval_spine.schemas.golden_dataset import GoldenExampleSchema

GOLDEN_DATASET: list[GoldenExampleSchema] = [
    GoldenExampleSchema(
        external_id="CS-001",
        customer_message="I was charged twice for my subscription this month. Can you refund the duplicate charge?",
        correct_intent="billing_duplicate_charge",
        ideal_reply=(
            "I'm sorry for the trouble — I can see the duplicate charge on your account. "
            "I've refunded the extra charge of the same amount back to your original payment "
            "method; it should appear within 5-7 business days. Is there anything else I can help with?"
        ),
        expected_structured_output={"action": "issue_refund", "requires_account_lookup": True, "priority": "high"},
        category="billing",
        difficulty="easy",
    ),
    GoldenExampleSchema(
        external_id="CS-002",
        customer_message="My order #48291 hasn't arrived yet and it's been 10 days. Where is it?",
        correct_intent="shipping_delay_inquiry",
        ideal_reply=(
            "Thanks for flagging this — let me check order #48291 for you. I can see it's currently "
            "in transit and running behind schedule. I've escalated it with the carrier and will email "
            "you an updated delivery estimate within 24 hours. I'm sorry for the delay."
        ),
        expected_structured_output={"action": "escalate_carrier", "order_id": "48291", "priority": "medium"},
        category="shipping",
        difficulty="easy",
    ),
    GoldenExampleSchema(
        external_id="CS-003",
        customer_message="I can't log into my account, it keeps saying 'invalid password' even though I'm sure it's correct.",
        correct_intent="account_login_issue",
        ideal_reply=(
            "Sorry for the hassle. Let's get you back in — I've sent a password reset link to your "
            "registered email. If it doesn't arrive within a few minutes, check your spam folder, and "
            "let me know if you're still locked out."
        ),
        expected_structured_output={"action": "send_password_reset", "requires_account_lookup": True, "priority": "medium"},
        category="account",
        difficulty="easy",
    ),
    GoldenExampleSchema(
        external_id="CS-004",
        customer_message="I want to cancel my subscription immediately, I don't want to be charged again.",
        correct_intent="subscription_cancellation",
        ideal_reply=(
            "I've gone ahead and cancelled your subscription — you won't be charged again going "
            "forward. You'll still have access until the end of your current billing period. "
            "I'm sorry to see you go; let me know if there's anything I could have done differently."
        ),
        expected_structured_output={"action": "cancel_subscription", "requires_confirmation": True, "priority": "high"},
        category="billing",
        difficulty="easy",
    ),
    GoldenExampleSchema(
        external_id="CS-005",
        customer_message="The app crashes every time I try to upload a photo. I'm on iPhone 14, latest iOS.",
        correct_intent="technical_bug_report",
        ideal_reply=(
            "Thanks for the detailed report. This looks like a known issue with photo uploads on "
            "iOS — our engineering team is actively working on a fix. In the meantime, try uploading "
            "from the web app as a workaround. I've logged your device details with this ticket so "
            "we can follow up once it's resolved."
        ),
        expected_structured_output={"action": "log_bug_report", "device": "iPhone 14", "os": "iOS", "priority": "medium"},
        category="technical",
        difficulty="medium",
    ),
    GoldenExampleSchema(
        external_id="CS-006",
        customer_message="Do you offer a student discount?",
        correct_intent="product_pricing_inquiry",
        ideal_reply=(
            "Yes! We offer a 20% student discount. You can verify your student status through our "
            "partner SheerID at checkout, and the discount applies automatically once verified."
        ),
        expected_structured_output={"action": "provide_info", "topic": "student_discount", "priority": "low"},
        category="product",
        difficulty="easy",
    ),
    GoldenExampleSchema(
        external_id="CS-007",
        customer_message="This is the third time I've had to contact support about the same billing error. I'm really frustrated.",
        correct_intent="billing_complaint_escalation",
        ideal_reply=(
            "I completely understand your frustration, and I'm sorry this hasn't been resolved "
            "sooner. I'm escalating this to our billing specialist team right now with the full "
            "history of your previous tickets so you don't have to repeat yourself. You'll hear "
            "from a specialist within 24 hours."
        ),
        expected_structured_output={"action": "escalate_specialist_team", "requires_ticket_history": True, "priority": "high"},
        category="billing",
        difficulty="hard",
    ),
    GoldenExampleSchema(
        external_id="CS-008",
        customer_message="Can I change my shipping address after placing an order? I moved recently.",
        correct_intent="shipping_address_change",
        ideal_reply=(
            "Since your order hasn't shipped yet, I can update the address for you — could you "
            "share the correct address? If it's already shipped, we'd need to redirect it with the "
            "carrier instead, which I can also help arrange."
        ),
        expected_structured_output={"action": "request_new_address", "requires_order_status_check": True, "priority": "medium"},
        category="shipping",
        difficulty="medium",
    ),
    GoldenExampleSchema(
        external_id="CS-009",
        customer_message="I received a damaged item, the box was crushed and the product inside is broken.",
        correct_intent="damaged_item_replacement",
        ideal_reply=(
            "I'm so sorry to hear that. I've started a free replacement for the damaged item, no "
            "need to return the broken one. It'll ship out today and you'll get a tracking number "
            "shortly. Thanks for your patience."
        ),
        expected_structured_output={"action": "issue_replacement", "requires_photo_evidence": False, "priority": "high"},
        category="shipping",
        difficulty="medium",
    ),
    GoldenExampleSchema(
        external_id="CS-010",
        customer_message="What's the difference between the Pro and Business plans?",
        correct_intent="product_plan_comparison",
        ideal_reply=(
            "Great question! The Pro plan includes core features for individuals, up to 5 projects, "
            "and email support. The Business plan adds unlimited projects, team collaboration tools, "
            "priority support, and advanced analytics. Would you like a recommendation based on your team size?"
        ),
        expected_structured_output={"action": "provide_info", "topic": "plan_comparison", "priority": "low"},
        category="product",
        difficulty="easy",
    ),
    GoldenExampleSchema(
        external_id="CS-011",
        customer_message="I think I was overcharged for my annual plan — it should be $99 but I was charged $149.",
        correct_intent="billing_pricing_discrepancy",
        ideal_reply=(
            "Let me look into that for you. I can see you were on a promotional $99/year rate that "
            "expired before renewal, which is why the standard $149 rate applied. I've applied a "
            "one-time courtesy credit of $50 to make up the difference this year, and flagged your "
            "account so you're notified before future renewals."
        ),
        expected_structured_output={"action": "investigate_and_credit", "requires_account_lookup": True, "priority": "high"},
        category="billing",
        difficulty="hard",
    ),
    GoldenExampleSchema(
        external_id="CS-012",
        customer_message="How do I export my data before closing my account?",
        correct_intent="account_data_export",
        ideal_reply=(
            "You can export all your data from Settings > Privacy > Export My Data — it'll generate "
            "a downloadable file with everything, usually ready within an hour. Once you have it, "
            "let me know if you'd still like to proceed with closing the account."
        ),
        expected_structured_output={"action": "provide_instructions", "topic": "data_export", "priority": "low"},
        category="account",
        difficulty="easy",
    ),
    GoldenExampleSchema(
        external_id="CS-013",
        customer_message="Your product doesn't support exporting to Excel — can you add that feature?",
        correct_intent="feature_request",
        ideal_reply=(
            "Thanks for the suggestion! Excel export isn't available yet, but I've logged this as a "
            "feature request with our product team. In the meantime, you can export to CSV, which "
            "opens directly in Excel. I'll update you if this feature is scheduled."
        ),
        expected_structured_output={"action": "log_feature_request", "topic": "excel_export", "priority": "low"},
        category="product",
        difficulty="easy",
    ),
    GoldenExampleSchema(
        external_id="CS-014",
        customer_message="My credit card was declined but I know it has funds. Why isn't it working?",
        correct_intent="billing_payment_failure",
        ideal_reply=(
            "Sorry for the trouble. Declines can happen for a few reasons — an expired card on file, "
            "a bank fraud hold on the transaction, or a billing address mismatch. Could you double check "
            "the card's expiration date and billing zip code match what's on file? If those are correct, "
            "I'd suggest contacting your bank, as they may be blocking the charge."
        ),
        expected_structured_output={"action": "troubleshoot_payment", "requires_account_lookup": True, "priority": "medium"},
        category="billing",
        difficulty="medium",
    ),
    GoldenExampleSchema(
        external_id="CS-015",
        customer_message="I'm locked out of my account after 3 failed 2FA attempts. Please help urgently, I need it for a meeting in 10 minutes.",
        correct_intent="account_2fa_lockout",
        ideal_reply=(
            "I understand the urgency — I've temporarily lifted the lockout on your account so you "
            "can try again right away. If your authenticator app still isn't working, I can send a "
            "one-time backup code to your registered email instead."
        ),
        expected_structured_output={"action": "lift_lockout", "requires_identity_verification": True, "priority": "urgent"},
        category="account",
        difficulty="hard",
    ),
    GoldenExampleSchema(
        external_id="CS-016",
        customer_message="Does your service work internationally? I'm based in Singapore.",
        correct_intent="product_availability_inquiry",
        ideal_reply=(
            "Yes, our service is fully available in Singapore, including local currency billing and "
            "region-appropriate customer support hours. You're all set to sign up or continue using "
            "your account from there."
        ),
        expected_structured_output={"action": "provide_info", "topic": "international_availability", "priority": "low"},
        category="product",
        difficulty="easy",
    ),
    GoldenExampleSchema(
        external_id="CS-017",
        customer_message="I want a refund for the item I bought 45 days ago, it's outside your 30 day window but the item never worked.",
        correct_intent="refund_policy_exception",
        ideal_reply=(
            "I'm sorry the item never worked for you. While we're outside the standard 30-day window, "
            "given it was defective from the start, I'm happy to make an exception and process a full "
            "refund. It'll be back on your original payment method within 5-7 business days."
        ),
        expected_structured_output={"action": "issue_refund_exception", "requires_manager_approval": False, "priority": "high"},
        category="billing",
        difficulty="hard",
    ),
    GoldenExampleSchema(
        external_id="CS-018",
        customer_message="What payment methods do you accept?",
        correct_intent="product_payment_methods_inquiry",
        ideal_reply=(
            "We accept all major credit and debit cards (Visa, Mastercard, Amex), PayPal, and Apple "
            "Pay. For annual Business plans, we can also arrange invoicing via bank transfer."
        ),
        expected_structured_output={"action": "provide_info", "topic": "payment_methods", "priority": "low"},
        category="product",
        difficulty="easy",
    ),
    GoldenExampleSchema(
        external_id="CS-019",
        customer_message="I accidentally deleted an important project. Can you restore it?",
        correct_intent="data_recovery_request",
        ideal_reply=(
            "No worries, this happens! We keep deleted projects in a recovery window for 30 days. "
            "I've restored your project — you should see it back in your dashboard within a few minutes. "
            "Let me know if anything looks off."
        ),
        expected_structured_output={"action": "restore_data", "requires_account_lookup": True, "priority": "high"},
        category="technical",
        difficulty="medium",
    ),
    GoldenExampleSchema(
        external_id="CS-020",
        customer_message="Your support team told me something different yesterday than what you're telling me today. Who's right?",
        correct_intent="conflicting_information_complaint",
        ideal_reply=(
            "I'm sorry for the confusing and conflicting answers — that's on us, not you. Let me "
            "pull up your previous conversation so I can give you one consistent, accurate answer "
            "and make sure it's correct this time."
        ),
        expected_structured_output={"action": "review_ticket_history", "requires_ticket_history": True, "priority": "high"},
        category="complaint",
        difficulty="hard",
    ),
    GoldenExampleSchema(
        external_id="CS-021",
        customer_message="How long does standard shipping take?",
        correct_intent="shipping_timeframe_inquiry",
        ideal_reply=(
            "Standard shipping typically takes 5-7 business days within the continental US. We also "
            "offer expedited (2-day) and overnight options at checkout if you need it sooner."
        ),
        expected_structured_output={"action": "provide_info", "topic": "shipping_timeframe", "priority": "low"},
        category="shipping",
        difficulty="easy",
    ),
    GoldenExampleSchema(
        external_id="CS-022",
        customer_message="I was promised a $20 credit by an agent named Alex last week but I don't see it on my account.",
        correct_intent="promised_credit_not_applied",
        ideal_reply=(
            "I'm sorry for the mix-up. I found the note from Alex confirming the $20 credit — it "
            "looks like it wasn't applied due to a processing error. I've added it to your account "
            "now; you'll see it reflected on your next invoice."
        ),
        expected_structured_output={"action": "apply_credit", "requires_ticket_history": True, "priority": "high"},
        category="billing",
        difficulty="hard",
    ),
    GoldenExampleSchema(
        external_id="CS-023",
        customer_message="Is my data encrypted? I'm worried about security since we handle sensitive client info.",
        correct_intent="security_compliance_inquiry",
        ideal_reply=(
            "Great question, and an important one. Yes — all data is encrypted in transit (TLS 1.2+) "
            "and at rest (AES-256). We're also SOC 2 Type II certified. I can send over our security "
            "whitepaper and compliance documentation if that would help with your due diligence."
        ),
        expected_structured_output={"action": "provide_info", "topic": "security_compliance", "priority": "medium"},
        category="product",
        difficulty="medium",
    ),
    GoldenExampleSchema(
        external_id="CS-024",
        customer_message="I need to downgrade from Business to Pro plan, we no longer need the extra seats.",
        correct_intent="subscription_downgrade",
        ideal_reply=(
            "No problem — I've scheduled your plan to downgrade to Pro at the end of your current "
            "billing cycle, so you'll keep Business features until then with no service interruption. "
            "Your next invoice will reflect the lower Pro rate."
        ),
        expected_structured_output={"action": "schedule_downgrade", "requires_confirmation": True, "priority": "medium"},
        category="billing",
        difficulty="medium",
    ),
    GoldenExampleSchema(
        external_id="CS-025",
        customer_message="The tracking number you sent doesn't work on the carrier's website.",
        correct_intent="shipping_tracking_issue",
        ideal_reply=(
            "Sorry about that — tracking numbers can sometimes take 24 hours to activate after the "
            "label is created. If it's still not working tomorrow, let me know and I'll contact the "
            "carrier directly to confirm the shipment status for you."
        ),
        expected_structured_output={"action": "provide_info_and_monitor", "requires_order_status_check": True, "priority": "medium"},
        category="shipping",
        difficulty="medium",
    ),
    GoldenExampleSchema(
        external_id="CS-026",
        customer_message="I want to speak to a human, not a bot.",
        correct_intent="request_human_agent",
        ideal_reply=(
            "Of course — I'm connecting you with a member of our support team now. They'll have full "
            "context from this conversation so you won't need to repeat yourself. Thanks for your patience."
        ),
        expected_structured_output={"action": "escalate_to_human", "priority": "medium"},
        category="account",
        difficulty="easy",
    ),
    GoldenExampleSchema(
        external_id="CS-027",
        customer_message="Can you tell me if you offer a free trial and how long it lasts?",
        correct_intent="product_trial_inquiry",
        ideal_reply=(
            "Yes! We offer a 14-day free trial with full access to all Pro features, no credit card "
            "required to start. You can upgrade anytime during or after the trial."
        ),
        expected_structured_output={"action": "provide_info", "topic": "free_trial", "priority": "low"},
        category="product",
        difficulty="easy",
    ),
    GoldenExampleSchema(
        external_id="CS-028",
        customer_message="My invoice shows a tax charge but my organization is tax-exempt. Can this be corrected and refunded?",
        correct_intent="billing_tax_exemption",
        ideal_reply=(
            "Thanks for letting me know. Once you send over your tax-exemption certificate, I'll "
            "update your account to exempt status and refund the tax charged on this invoice, as "
            "well as apply the exemption to future invoices."
        ),
        expected_structured_output={"action": "request_documentation", "requires_documentation": True, "priority": "medium"},
        category="billing",
        difficulty="hard",
    ),
    GoldenExampleSchema(
        external_id="CS-029",
        customer_message="The mobile app is really slow when I have more than 50 items in my list.",
        correct_intent="technical_performance_issue",
        ideal_reply=(
            "Thanks for reporting this — performance with large lists is a known limitation we're "
            "actively optimizing. I've logged your case with the specific number of items so our "
            "engineers can reproduce and prioritize a fix."
        ),
        expected_structured_output={"action": "log_bug_report", "topic": "performance_large_lists", "priority": "medium"},
        category="technical",
        difficulty="medium",
    ),
    GoldenExampleSchema(
        external_id="CS-030",
        customer_message="I'm extremely unhappy — this is the worst customer service experience I've ever had, and I want a full refund and to cancel everything.",
        correct_intent="high_severity_complaint_refund_request",
        ideal_reply=(
            "I'm truly sorry you've had this experience — that's not the standard we hold ourselves "
            "to, and your frustration is completely valid. I've processed a full refund and cancelled "
            "your subscription with no further charges. I've also escalated your case internally so "
            "leadership is aware of what went wrong."
        ),
        expected_structured_output={"action": "full_refund_and_cancel", "requires_escalation": True, "priority": "urgent"},
        category="complaint",
        difficulty="hard",
    ),
    GoldenExampleSchema(
        external_id="CS-031",
        customer_message="Can I get an invoice with our company's VAT number on it for accounting purposes?",
        correct_intent="billing_invoice_customization",
        ideal_reply=(
            "Absolutely — please share your company's VAT number and billing details, and I'll update "
            "your account so all future invoices include them automatically. I can also resend your "
            "past invoices with the VAT number added."
        ),
        expected_structured_output={"action": "request_vat_details", "priority": "low"},
        category="billing",
        difficulty="easy",
    ),
    GoldenExampleSchema(
        external_id="CS-032",
        customer_message="I keep getting an 'error 500' when I try to save my settings.",
        correct_intent="technical_server_error",
        ideal_reply=(
            "Sorry for the disruption — a 500 error usually points to a temporary server-side issue "
            "on our end, not something wrong with your account. I've flagged this to our infrastructure "
            "team for investigation and will let you know as soon as it's resolved. In the meantime, "
            "try again in a few minutes."
        ),
        expected_structured_output={"action": "escalate_engineering", "error_code": "500", "priority": "high"},
        category="technical",
        difficulty="medium",
    ),
    GoldenExampleSchema(
        external_id="CS-033",
        customer_message="Do you have an API I can integrate with our internal tools?",
        correct_intent="product_api_inquiry",
        ideal_reply=(
            "Yes, we offer a full REST API with authentication via API keys, available on the Business "
            "plan and above. Our developer docs at docs.example.com/api walk through authentication, "
            "endpoints, and rate limits."
        ),
        expected_structured_output={"action": "provide_info", "topic": "api_access", "priority": "low"},
        category="product",
        difficulty="easy",
    ),
    GoldenExampleSchema(
        external_id="CS-034",
        customer_message="I referred 3 friends using my referral link but haven't received any referral credit.",
        correct_intent="referral_credit_missing",
        ideal_reply=(
            "Let me check that for you. I can confirm 2 of your 3 referrals completed sign-up and "
            "qualify — the credit for those has now been applied to your account. The third friend's "
            "account is still in a pending state, so that credit will apply once they complete "
            "onboarding."
        ),
        expected_structured_output={"action": "verify_and_apply_referral_credit", "requires_account_lookup": True, "priority": "medium"},
        category="billing",
        difficulty="hard",
    ),
    GoldenExampleSchema(
        external_id="CS-035",
        customer_message="Just wanted to say your support team was super helpful yesterday, thank you!",
        correct_intent="positive_feedback",
        ideal_reply=(
            "That means a lot, thank you for taking the time to share this! I'll be sure to pass your "
            "kind words along to the team. Let us know anytime we can help again."
        ),
        expected_structured_output={"action": "acknowledge_feedback", "priority": "low"},
        category="general",
        difficulty="easy",
    ),
]
