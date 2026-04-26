from datetime import datetime, timezone


def validate_user(data: dict) -> tuple[dict | None, str | None]:
    """Validate and sanitize user registration input."""
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not name:
        return None, "Name is required"
    if not email or "@" not in email:
        return None, "A valid email is required"
    if len(password) < 6:
        return None, "Password must be at least 6 characters"

    return {"name": name, "email": email, "password": password}, None


def validate_transaction(data: dict, user_id: str) -> tuple[dict | None, str | None]:
    """Validate and sanitize transaction input."""
    title = (data.get("title") or "").strip()
    amount = data.get("amount")
    category = (data.get("category") or "").strip()
    tx_type = (data.get("type") or "").strip().lower()
    date_str = data.get("date") or ""
    note = (data.get("note") or "").strip()

    if not title:
        return None, "Title is required"

    try:
        amount = float(amount)
        if amount <= 0:
            raise ValueError
    except (TypeError, ValueError):
        return None, "Amount must be a positive number"

    if tx_type not in ("income", "expense"):
        return None, "Type must be 'income' or 'expense'"

    if not category:
        return None, "Category is required"

    # Parse date or fallback to now
    try:
        parsed_date = datetime.fromisoformat(date_str) if date_str else datetime.now(timezone.utc)
    except ValueError:
        parsed_date = datetime.now(timezone.utc)

    return {
        "user_id": user_id,
        "title": title,
        "amount": amount,
        "category": category,
        "type": tx_type,
        "date": parsed_date,
        "note": note,
        "created_at": datetime.now(timezone.utc),
    }, None