from flask import Blueprint, request, jsonify, g
import anthropic
import os
from config.db import get_db
from middleware.auth import require_auth
from dotenv import load_dotenv

load_dotenv()

assistant_bp = Blueprint("assistant", __name__)

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")


def _build_financial_context(user_id: str) -> str:
    """Pull user's transaction data and format it for the system prompt."""
    db = get_db()
    docs = list(db["transactions"].find({"user_id": user_id}).sort("date", -1).limit(20))

    if not docs:
        return "The user has no transactions recorded yet."

    income = sum(d["amount"] for d in docs if d["type"] == "income")
    expense = sum(d["amount"] for d in docs if d["type"] == "expense")
    balance = income - expense

    lines = [
        f"Total income (from last 20 transactions): ₹{income:,.2f}",
        f"Total expenses (from last 20 transactions): ₹{expense:,.2f}",
        f"Net balance: ₹{balance:,.2f}",
        "",
        "Recent transactions (newest first):",
    ]
    for d in docs[:10]:
        sign = "+" if d["type"] == "income" else "-"
        date_str = d["date"].strftime("%d %b %Y") if d.get("date") else "unknown date"
        lines.append(f"  {sign}₹{d['amount']:,.2f} | {d['title']} | {d['category']} | {date_str}")

    return "\n".join(lines)


SYSTEM_PROMPT_TEMPLATE = """You are a smart, friendly personal finance assistant for WealthTracker — a personal finance app.
You help users understand their spending, plan budgets, and make better financial decisions.
Be concise, practical, and encouraging. Use Indian Rupees (₹) when referencing amounts.

Here is the user's current financial snapshot:
{context}

Answer the user's question based on this data when relevant. If the question is not finance-related, gently redirect."""


@assistant_bp.route("/chat", methods=["POST"])
@require_auth
def chat():
    data = request.get_json(silent=True) or {}
    user_message = (data.get("message") or "").strip()

    if not user_message:
        return jsonify({"error": "Message is required"}), 400

    if not ANTHROPIC_API_KEY:
        return jsonify({"error": "Anthropic API key not configured"}), 503

    # Build financial context for system prompt
    try:
        financial_context = _build_financial_context(g.user_id)
    except Exception:
        financial_context = "Could not load transaction data."

    system_prompt = SYSTEM_PROMPT_TEMPLATE.format(context=financial_context)

    # Call Anthropic API
    try:
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}],
        )
        reply = response.content[0].text
        return jsonify({"reply": reply}), 200

    except anthropic.APIConnectionError:
        return jsonify({"error": "Could not reach Anthropic API"}), 503
    except anthropic.AuthenticationError:
        return jsonify({"error": "Invalid Anthropic API key"}), 401
    except Exception as e:
        return jsonify({"error": f"AI error: {str(e)}"}), 500