from flask import Blueprint, request, jsonify, g
from bson import ObjectId
from config.db import get_db
from middleware.auth import require_auth
from models.schemas import validate_transaction

transactions_bp = Blueprint("transactions", __name__)


def serialize_tx(doc: dict) -> dict:
    """Convert a MongoDB document to a JSON-serializable dict."""
    return {
        "_id": str(doc["_id"]),
        "user_id": doc.get("user_id"),
        "title": doc.get("title"),
        "amount": doc.get("amount"),
        "category": doc.get("category"),
        "type": doc.get("type"),
        "date": doc["date"].isoformat() if doc.get("date") else None,
        "note": doc.get("note", ""),
        "created_at": doc["created_at"].isoformat() if doc.get("created_at") else None,
    }


@transactions_bp.route("", methods=["GET"])
@require_auth
def get_transactions():
    db = get_db()
    query = {"user_id": g.user_id}

    # Optional filters from query params
    tx_type = request.args.get("type")
    if tx_type in ("income", "expense"):
        query["type"] = tx_type

    docs = list(
        db["transactions"]
        .find(query)
        .sort("date", -1)
    )
    return jsonify([serialize_tx(d) for d in docs]), 200


@transactions_bp.route("", methods=["POST"])
@require_auth
def add_transaction():
    data = request.get_json(silent=True) or {}
    sanitized, error = validate_transaction(data, g.user_id)
    if error:
        return jsonify({"error": error}), 400

    db = get_db()
    result = db["transactions"].insert_one(sanitized)
    sanitized["_id"] = result.inserted_id
    return jsonify(serialize_tx(sanitized)), 201


@transactions_bp.route("/<tx_id>", methods=["DELETE"])
@require_auth
def delete_transaction(tx_id: str):
    try:
        obj_id = ObjectId(tx_id)
    except Exception:
        return jsonify({"error": "Invalid transaction ID"}), 400

    db = get_db()
    result = db["transactions"].delete_one({"_id": obj_id, "user_id": g.user_id})
    if result.deleted_count == 0:
        return jsonify({"error": "Transaction not found or not yours"}), 404

    return jsonify({"message": "Deleted"}), 200


@transactions_bp.route("/summary", methods=["GET"])
@require_auth
def get_summary():
    """Return total income, expenses and net balance for the current user."""
    db = get_db()
    pipeline = [
        {"$match": {"user_id": g.user_id}},
        {"$group": {
            "_id": "$type",
            "total": {"$sum": "$amount"}
        }}
    ]
    results = list(db["transactions"].aggregate(pipeline))
    totals = {r["_id"]: r["total"] for r in results}
    income = totals.get("income", 0)
    expense = totals.get("expense", 0)
    return jsonify({
        "income": income,
        "expense": expense,
        "balance": income - expense,
    }), 200