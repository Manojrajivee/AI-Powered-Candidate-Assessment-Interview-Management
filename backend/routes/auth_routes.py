"""Candidate Authentication, Invitation Verification, and JWT Login routes."""

from flask import Blueprint, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from db import execute_query, fetch_all, fetch_one, parse_json_field
from services.jwt_service import create_access_token

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _mask_email(email: str) -> str:
    if "@" not in email:
        return email
    local, domain = email.split("@", 1)
    prefix = local[:2] if len(local) > 2 else local[:1]
    return f"{prefix}***@{domain}"


def _build_candidate_session(row: dict) -> dict:
    token = create_access_token({
        "role": "candidate",
        "candidate_id": row["candidate_id"],
        "invitation_id": row["invitation_id"],
        "email": row["email"],
        "full_name": row["full_name"],
    })
    return {
        "access_token": token,
        "role": "candidate",
        "candidate": {
            "id": row["candidate_id"],
            "full_name": row["full_name"],
            "email": row["email"],
            "identity_verified": bool(row["identity_verified"]),
        },
        "invitation": {
            "id": row["invitation_id"],
            "invitation_token": row["invitation_token"],
            "company_name": row["company_name"],
            "job_title": row["job_title"],
            "application_status": row["application_status"],
        },
    }


@auth_bp.get("/demo-invitations")
def get_demo_invitations():
    """Return seeded demo invitations for quick Module 2 evaluation."""
    rows = fetch_all(
        """SELECT i.invitation_token, i.company_name, i.job_title, i.application_status,
                  c.full_name, c.email, c.verification_code
           FROM invitations i
           JOIN candidates c ON c.id = i.candidate_id
           ORDER BY i.id ASC"""
    )
    return jsonify({"invitations": rows})


@auth_bp.get("/invite/<token>")
def inspect_invitation(token: str):
    """Validate unique invitation link received by email from Module 1."""
    row = fetch_one(
        """SELECT i.id AS invitation_id, i.invitation_token, i.company_name, i.job_title,
                  i.available_from, i.deadline_at, i.application_status,
                  c.id AS candidate_id, c.full_name, c.email, c.identity_verified,
                  c.password_hash
           FROM invitations i
           JOIN candidates c ON c.id = i.candidate_id
           WHERE i.invitation_token = %s""",
        (token.strip(),),
    )
    if not row:
        return jsonify({"error": "Invalid or expired invitation link"}), 404

    return jsonify({
        "invitation_token": row["invitation_token"],
        "company_name": row["company_name"],
        "job_title": row["job_title"],
        "candidate_name": row["full_name"],
        "masked_email": _mask_email(row["email"]),
        "available_from": str(row["available_from"]),
        "deadline_at": str(row["deadline_at"]),
        "application_status": row["application_status"],
        "identity_verified": bool(row["identity_verified"]),
        "has_password": bool(row["password_hash"]),
    })


@auth_bp.post("/verify")
def verify_candidate_identity():
    """Verify candidate identity using invitation token, email, and verification code."""
    data = request.get_json(silent=True) or {}
    token = (data.get("invitation_token") or "").strip()
    email = (data.get("email") or "").strip().lower()
    verification_code = (data.get("verification_code") or "").strip()
    password = (data.get("password") or "").strip()

    if not token or not email or not verification_code:
        return jsonify({"error": "invitation_token, email, and verification_code are required"}), 400

    row = fetch_one(
        """SELECT i.id AS invitation_id, i.invitation_token, i.company_name, i.job_title,
                  i.application_status, c.id AS candidate_id, c.full_name, c.email,
                  c.identity_verified, c.verification_code
           FROM invitations i
           JOIN candidates c ON c.id = i.candidate_id
           WHERE i.invitation_token = %s AND LOWER(c.email) = %s""",
        (token, email),
    )
    if not row:
        return jsonify({"error": "No matching invitation found for that email"}), 404

    if row["verification_code"].strip().upper() != verification_code.upper():
        return jsonify({"error": "Invalid identity verification code"}), 401

    if password:
        pwd_hash = generate_password_hash(password)
        execute_query(
            "UPDATE candidates SET identity_verified = 1, password_hash = %s WHERE id = %s",
            (pwd_hash, row["candidate_id"]),
        )
    else:
        execute_query(
            "UPDATE candidates SET identity_verified = 1 WHERE id = %s",
            (row["candidate_id"],),
        )

    if row["application_status"] == "Invited":
        execute_query(
            "UPDATE invitations SET application_status = 'Verified' WHERE id = %s",
            (row["invitation_id"],),
        )
        row["application_status"] = "Verified"

    row["identity_verified"] = 1
    return jsonify(_build_candidate_session(row))


@auth_bp.post("/login")
def candidate_login():
    """Secure candidate login via email + password OR invitation token + verification code."""
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = (data.get("password") or "").strip()
    invitation_token = (data.get("invitation_token") or "").strip()
    verification_code = (data.get("verification_code") or "").strip()

    if not email:
        return jsonify({"error": "Email is required"}), 400

    if invitation_token:
        row = fetch_one(
            """SELECT i.id AS invitation_id, i.invitation_token, i.company_name, i.job_title,
                      i.application_status, c.id AS candidate_id, c.full_name, c.email,
                      c.identity_verified, c.verification_code, c.password_hash
               FROM invitations i
               JOIN candidates c ON c.id = i.candidate_id
               WHERE LOWER(c.email) = %s AND i.invitation_token = %s""",
            (email, invitation_token),
        )
    else:
        row = fetch_one(
            """SELECT i.id AS invitation_id, i.invitation_token, i.company_name, i.job_title,
                      i.application_status, c.id AS candidate_id, c.full_name, c.email,
                      c.identity_verified, c.verification_code, c.password_hash
               FROM invitations i
               JOIN candidates c ON c.id = i.candidate_id
               WHERE LOWER(c.email) = %s
               ORDER BY i.id DESC LIMIT 1""",
            (email,),
        )

    if not row:
        return jsonify({"error": "Invalid credentials"}), 401

    authenticated = False
    if password and row["password_hash"] and check_password_hash(row["password_hash"], password):
        authenticated = True
    elif verification_code and row["verification_code"].strip().upper() == verification_code.upper():
        authenticated = True

    if not authenticated:
        return jsonify({"error": "Invalid password or verification code"}), 401

    return jsonify(_build_candidate_session(row))


@auth_bp.post("/recruiter-login")
def recruiter_login():
    """Issue a Recruiter JWT for accessing Module 2 Recruiter Dashboard Integration views."""
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "recruiter@apexcloud.example").strip()
    name = (data.get("name") or "Module 1 Recruiter").strip()

    token = create_access_token({
        "role": "recruiter",
        "email": email,
        "full_name": name,
    })
    return jsonify({
        "access_token": token,
        "role": "recruiter",
        "recruiter": {"full_name": name, "email": email},
    })
