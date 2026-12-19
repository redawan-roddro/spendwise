CATEGORY_RULES: dict[str, tuple[str, ...]] = {
    "income": ("payroll", "salary", "deposit", "refund", "transfer in"),
    "groceries": ("trader joe", "whole foods", "safeway", "kroger", "aldi", "grocery", "supermarket"),
    "dining": ("starbucks", "mcdonald", "chipotle", "restaurant", "cafe", "coffee", "doordash", "uber eats"),
    "subscriptions": ("netflix", "spotify", "hulu", "disney+", "youtube", "github", "openai", "icloud"),
    "transport": ("uber", "lyft", "shell", "chevron", "gas", "transit", "metro", "parking"),
    "utilities": ("comcast", "verizon", "at&t", "electric", "water", "internet", "t-mobile"),
    "shopping": ("amazon", "target", "walmart", "best buy", "ikea", "ebay"),
}


def categorize_description(description: str, amount_cents: int | None = None) -> str:
    text = " ".join(description.lower().split())

    for category, keywords in CATEGORY_RULES.items():
        if any(keyword in text for keyword in keywords):
            return category

    if amount_cents is not None and amount_cents > 0:
        return "income"

    return "uncategorized"
