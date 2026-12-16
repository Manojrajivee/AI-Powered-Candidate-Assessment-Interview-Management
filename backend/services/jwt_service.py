"""JWT authentication and authorization helpers."""

from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import g, jsonify, request

from config import Config


def create_access_token(payload: dict) -> str:
    now = datetime.now(timezone.utc)
    token_payload = {
        **payload,
        "iat": now,
        "exp": now + timedelta(hours=Config.JWT_EXPIRY_HOURS),
    }
    return jwt.encode(token_payload, Config.JWT_SECRET_KEY, algorithm="HS256")


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, Config.JWT_SECRET_KEY, algorithms=["HS256"])


def _extract_bearer_token():
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return None
    return auth_header.split(" ", 1)[1].strip()


def candidate_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = _extract_bearer_token()
        if not token:
            return jsonify({"error": "Missing or invalid Authorization Bearer token"}), 401
        try:
            claims = decode_access_token(token)
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Session expired. Please log in again."}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid authentication token"}), 401

        if claims.get("role") not in ("candidate", "recruiter"):
            return jsonify({"error": "Unauthorized role"}), 403

        g.current_user = claims
        return fn(*args, **kwargs)

    return wrapper


def recruiter_or_api_key_required(fn):
    """Allow either a Recruiter JWT or Module 1 service-to-service X-Module-API-Key."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        api_key = request.headers.get("X-Module-API-Key", "")
        if api_key and api_key == Config.MODULE1_API_KEY:
            g.current_user = {"role": "module1_service", "service": "module1"}
            return fn(*args, **kwargs)

        token = _extract_bearer_token()
        if not token:
            return jsonify({"error": "Recruiter JWT or X-Module-API-Key required"}), 401
        try:
            claims = decode_access_token(token)
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Session expired"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token"}), 401

        if claims.get("role") != "recruiter":
            return jsonify({"error": "Recruiter access required"}), 403

        g.current_user = claims
        return fn(*args, **kwargs)

    return wrapper
