from flask import Blueprint, request, jsonify
import bcrypt
from config.db import get_db
from models.schemas import validate_user
from utils.jwt import create_token

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    sanitized, error = validate_user(data)
    if error:
        return jsonify({"error": error}), 400

    db = get_db()
    users = db["users"]

    # Check duplicate email
    if users.find_one({"email": sanitized["email"]}):
        return jsonify({"error": "Email is already registered"}), 409

    # Hash password
    hashed = bcrypt.hashpw(sanitized["password"].encode(), bcrypt.gensalt())
    doc = {
        "name": sanitized["name"],
        "email": sanitized["email"],
        "password": hashed,
    }
    result = users.insert_one(doc)
    user_id = str(result.inserted_id)

    token = create_token({"user_id": user_id, "name": sanitized["name"]})
    return jsonify({"token": token, "name": sanitized["name"]}), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    db = get_db()
    user = db["users"].find_one({"email": email})
    if not user:
        return jsonify({"error": "Invalid email or password"}), 401

    if not bcrypt.checkpw(password.encode(), user["password"]):
        return jsonify({"error": "Invalid email or password"}), 401

    user_id = str(user["_id"])
    token = create_token({"user_id": user_id, "name": user["name"]})
    return jsonify({"token": token, "name": user["name"]}), 200