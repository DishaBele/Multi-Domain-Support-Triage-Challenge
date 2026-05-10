import pandas as pd
KNOWLEDGE_BASE = {
    "apply tab": "Ensure profile is complete. Apply button appears only for eligible users.",
    "resume builder": "Try clearing cache or incognito mode.",
    "mock interview": "Check internet and browser compatibility.",
    "payment": "Contact billing support with transaction ID.",
    "refund": "Refunds are handled by billing team.",
    "visa stolen": "Immediately block card via Visa support.",
    "claude not working": "Check service status or API keys.",
    "hackerrank test": "Ensure browser/system requirements are met."
}
def kb_search(text):
    t = text.lower()
    for key, value in KNOWLEDGE_BASE.items():
        if key in t:
            return value
    return None

def risk_score(text, request_type):
    t = text.lower()
    score = 0

    risky_words = ["fraud", "stolen", "hack", "unauthorized", "blocked"]
    score += sum(2 for w in risky_words if w in t)

    if request_type in ["fraud", "account_access"]:
        score += 3

    if len(t.split()) < 4:
        score += 2

    return score


# --- classify request type ---
def classify_request_type(text):
    t = text.lower()

    scores = {
        "bug": 0,
        "billing": 0,
        "fraud": 0,
        "account_access": 0,
        "feature_request": 0,
        "general": 0
    }

    # BUG / TECH ISSUE
    if any(w in t for w in ["error", "not working", "issue", "bug", "failed", "down"]):
        scores["bug"] += 3

    # BILLING / PAYMENT
    if any(w in t for w in ["payment", "refund", "charge", "billing", "invoice"]):
        scores["billing"] += 3

    # FRAUD / SECURITY
    if any(w in t for w in ["fraud", "stolen", "unauthorized", "hack", "suspicious"]):
        scores["fraud"] += 4

    # ACCOUNT ACCESS
    if any(w in t for w in ["login", "password", "blocked", "access", "account"]):
        scores["account_access"] += 3

    # FEATURE REQUEST
    if any(w in t for w in ["feature", "add", "request", "improve"]):
        scores["feature_request"] += 2

    # PICK BEST MATCH
    best_type = max(scores, key=scores.get)

    # if everything is zero → fallback
    if scores[best_type] == 0:
        return "general"

    return best_type


# --- detect product ---
def detect_product(company, text):
    t = text.lower()

    if isinstance(company, str) and company.strip().lower() != "none":
        return company

    products = {
        "visa": "Visa",
        "claude": "Claude",
        "hackerrank": "HackerRank"
    }

    for k, v in products.items():
        if k in t:
            return v

    return "Unknown"


# --- escalation logic ---
def should_escalate(text, request_type):
    t = text.lower()

    if "site is down" in t or "none of the pages" in t:
        return True, "System-wide failure"

    if any(x in t for x in [
        "identity theft", "stolen", "fraud",
        "unauthorized", "hacked", "blocked", "suspicious"
    ]):
        return True, "Sensitive financial/security issue"

    if len(t.split()) < 2:
        return True, "Unclear input"

    return False, "Safe"
def confidence_score(status, request_type, risk):
    score = 0.5

    # escalation = high confidence
    if status == "escalated":
        return 1.0

    # strong structured types
    if request_type in ["bug", "billing", "fraud"]:
        score += 0.2

    # risk influence
    if risk >= 4:
        score += 0.2
    elif risk >= 2:
        score += 0.1

    # cap between 0 and 1
    return round(min(score, 1.0), 2)


# --- response ---
def generate_response(status, request_type, text, product_area):
    t = text.lower()

    # 1. Escalation FIRST
    if status == "escalated":
        return "This issue requires further investigation. Please contact official support."

    # 3. Specific smart rules (IMPORTANT)
    if "apply tab" in t:
        return "Please ensure your profile is complete and you meet eligibility criteria. The apply button appears only for eligible challenges."

    if "resume builder" in t:
        return "Try refreshing the page or using incognito mode. Resume builder issues are often browser-related."

    if "mock interview" in t or "interview stopped" in t:
        return "Please check your internet connection and browser compatibility. If the issue persists, contact support."

    if "payment" in t or "refund" in t:
        return "Please verify payment details and contact billing support for refund processing."

    if "claude" in t and "not working" in t:
        return "Check service status or API configuration. Retry your request."

    if "hackerrank" in t and "test" in t:
        return "Ensure browser/system requirements are met before retrying."
    kb_answer = kb_search(t)
    if kb_answer:
       return kb_answer

    # 4. Type-based fallback
    if request_type == "bug":
        return "Try refreshing the page, clearing cache, or checking your internet connection."

    if request_type == "general":
         return "This request is outside the scope of support services."

    # 5. final fallback
    return f"[AUTO-TRIAGE] {request_type} issue for {product_area}. Please check help center or escalate if unresolved."

# --- justification ---
def generate_justification(status, reason):
    if status == "escalated":
        return f"Escalated due to {reason}, which requires human intervention."

    return "Replied because the issue is common, low-risk, and can be handled using known support guidance."


# --- process ticket ---
def process_ticket(issue, subject, company):
    text = f"{subject} {issue}"

    request_type = classify_request_type(text)
    product_area = detect_product(company, text)
    risk = risk_score(text, request_type)

    if risk >= 4:
         esc = True
         reason = "High risk detected"
    else:
         esc, reason = should_escalate(text, request_type)
    status = "escalated" if esc else "replied"

    response = generate_response(status, request_type, text, product_area)
    justification = generate_justification(status, reason)
    

    return {
    "status": status,
    "product_area": product_area,
    "response": response,
    "justification": justification,
    "request_type": request_type,
    "confidence": confidence_score(status, request_type, risk)
}


# --- main ---
df = pd.read_csv("support_tickets.csv")

results = []

for _, row in df.iterrows():
    results.append(process_ticket(row["issue"], row["subject"], row["company"]))

output = pd.DataFrame(results)
import os

if os.path.exists("output.csv"):
    os.remove("output.csv")

output.to_csv("output.csv", index=False)


print(" Done! output.csv created.")

