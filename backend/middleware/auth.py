from functools import wraps
from flask import request, jsonify, g
from utils.jwt import verify_token


def require_auth(f):
    """Decorator that validates the Bearer token and sets g.user_id."""
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Missing or invalid Authorization header"}), 401

        token = auth_header.split(" ", 1)[1]
        payload = verify_token(token)
        if payload is None:
            return jsonify({"error": "Token is invalid or expired"}), 401

        g.user_id = payload.get("user_id")
        g.user_name = payload.get("name", "")
        return f(*args, **kwargs)

    return decorated