"""Online Video Interview Management and WebRTC Signaling routes."""

import uuid
from flask import Blueprint, g, jsonify, request

from config import Config
from db import execute_query, fetch_all, fetch_one, parse_json_field, serialize_json
from services.jwt_service import candidate_required

video_bp = Blueprint("video_interviews", __name__, url_prefix="/api/video-interviews")

VALID_STATUSES = {"Scheduled", "In Progress", "Completed", "Cancelled", "Rescheduled"}


def _format_interview(row: dict) -> dict:
    return {
        "id": row["id"],
        "invitation_id": row["invitation_id"],
        "room_id": row["room_id"],
        "interviewer_name": row["interviewer_name"],
        "interviewer_email": row["interviewer_email"] or "",
        "scheduled_at": str(row["scheduled_at"]),
        "duration_minutes": row["duration_minutes"],
        "meeting_link": row["meeting_link"],
        "status": row["status"],
        "notes": row["notes"] or "",
        "candidate_name": row.get("full_name"),
        "job_title": row.get("job_title"),
        "company_name": row.get("company_name"),
    }


@video_bp.get("")
@candidate_required
def list_video_interviews():
    role = g.current_user.get("role")
    if role == "recruiter":
        rows = fetch_all(
            """SELECT v.*, c.full_name, i.job_title, i.company_name
               FROM video_interviews v
               JOIN invitations i ON i.id = v.invitation_id
               JOIN candidates c ON c.id = i.candidate_id
               ORDER BY v.scheduled_at DESC"""
        )
    else:
        invitation_id = g.current_user.get("invitation_id")
        rows = fetch_all(
            """SELECT v.*, c.full_name, i.job_title, i.company_name
               FROM video_interviews v
               JOIN invitations i ON i.id = v.invitation_id
               JOIN candidates c ON c.id = i.candidate_id
               WHERE v.invitation_id = %s
               ORDER BY v.scheduled_at DESC""",
            (invitation_id,),
        )
    return jsonify({"interviews": [_format_interview(r) for r in rows]})


@video_bp.post("/schedule")
@candidate_required
def schedule_video_interview():
    data = request.get_json(silent=True) or {}
    role = g.current_user.get("role")
    invitation_id = data.get("invitation_id") if role == "recruiter" and data.get("invitation_id") else g.current_user.get("invitation_id")

    interviewer_name = (data.get("interviewer_name") or "Technical Interview Panel").strip()
    interviewer_email = (data.get("interviewer_email") or "panel@company.example").strip()
    scheduled_at = (data.get("scheduled_at") or "").strip().replace("T", " ")
    duration_minutes = int(data.get("duration_minutes") or 45)
    notes = (data.get("notes") or "").strip()

    if not invitation_id or not scheduled_at:
        return jsonify({"error": "invitation_id and scheduled_at are required"}), 400
    if len(scheduled_at) == 16:
        scheduled_at = f"{scheduled_at}:00"

    room_id = f"room-{uuid.uuid4().hex[:10]}"
    meeting_link = f"{Config.FRONTEND_BASE_URL}/video-interview/{room_id}"

    new_id = execute_query(
        """INSERT INTO video_interviews
           (invitation_id, room_id, interviewer_name, interviewer_email, scheduled_at,
            duration_minutes, meeting_link, status, notes)
           VALUES (%s, %s, %s, %s, %s, %s, %s, 'Scheduled', %s)""",
        (invitation_id, room_id, interviewer_name, interviewer_email, scheduled_at, duration_minutes, meeting_link, notes),
    )

    execute_query(
        "UPDATE invitations SET application_status = 'Interview Scheduled' WHERE id = %s AND application_status NOT IN ('Selected', 'Rejected')",
        (invitation_id,),
    )

    row = fetch_one(
        """SELECT v.*, c.full_name, i.job_title, i.company_name
           FROM video_interviews v
           JOIN invitations i ON i.id = v.invitation_id
           JOIN candidates c ON c.id = i.candidate_id
           WHERE v.id = %s""",
        (new_id,),
    )
    return jsonify({"interview": _format_interview(row)}), 201


@video_bp.patch("/<int:interview_id>/status")
@candidate_required
def update_video_interview_status(interview_id: int):
    data = request.get_json(silent=True) or {}
    status = (data.get("status") or "").strip()
    scheduled_at = (data.get("scheduled_at") or "").strip().replace("T", " ")
    notes = data.get("notes")

    if status and status not in VALID_STATUSES:
        return jsonify({"error": f"Invalid status. Must be one of {sorted(VALID_STATUSES)}"}), 400

    existing = fetch_one("SELECT * FROM video_interviews WHERE id = %s", (interview_id,))
    if not existing:
        return jsonify({"error": "Video interview not found"}), 404

    if g.current_user.get("role") != "recruiter" and existing["invitation_id"] != g.current_user.get("invitation_id"):
        return jsonify({"error": "Forbidden"}), 403

    new_status = status or existing["status"]
    new_time = (f"{scheduled_at}:00" if len(scheduled_at) == 16 else scheduled_at) or str(existing["scheduled_at"])
    new_notes = notes if notes is not None else existing["notes"]

    execute_query(
        "UPDATE video_interviews SET status = %s, scheduled_at = %s, notes = %s WHERE id = %s",
        (new_status, new_time, new_notes, interview_id),
    )

    row = fetch_one(
        """SELECT v.*, c.full_name, i.job_title, i.company_name
           FROM video_interviews v
           JOIN invitations i ON i.id = v.invitation_id
           JOIN candidates c ON c.id = i.candidate_id
           WHERE v.id = %s""",
        (interview_id,),
    )
    return jsonify({"interview": _format_interview(row)})


@video_bp.get("/room/<room_id>")
@candidate_required
def get_video_room(room_id: str):
    row = fetch_one(
        """SELECT v.*, c.full_name, i.job_title, i.company_name
           FROM video_interviews v
           JOIN invitations i ON i.id = v.invitation_id
           JOIN candidates c ON c.id = i.candidate_id
           WHERE v.room_id = %s""",
        (room_id,),
    )
    if not row:
        return jsonify({"error": "Video interview room not found"}), 404

    return jsonify({"room": _format_interview(row)})


@video_bp.post("/room/<room_id>/signal")
@candidate_required
def post_webrtc_signal(room_id: str):
    data = request.get_json(silent=True) or {}
    signal_type = (data.get("signal_type") or "").strip()
    payload = data.get("payload") or {}
    sender_id = (data.get("sender_id") or "").strip()
    sender_role = g.current_user.get("role", "candidate")

    if not signal_type or not sender_id:
        return jsonify({"error": "signal_type and sender_id are required"}), 400

    signal_id = execute_query(
        """INSERT INTO webrtc_signals (room_id, sender_role, sender_id, signal_type, payload_json)
           VALUES (%s, %s, %s, %s, %s)""",
        (room_id, sender_role, sender_id, signal_type, serialize_json(payload)),
    )

    if signal_type == "join":
        execute_query(
            "UPDATE video_interviews SET status = 'In Progress' WHERE room_id = %s AND status = 'Scheduled'",
            (room_id,),
        )

    return jsonify({"id": signal_id, "queued": True}), 201


@video_bp.get("/room/<room_id>/signals")
@candidate_required
def poll_webrtc_signals(room_id: str):
    after_id = int(request.args.get("after_id", 0))
    exclude_sender = (request.args.get("sender_id") or "").strip()

    if exclude_sender:
        rows = fetch_all(
            """SELECT id, sender_role, sender_id, signal_type, payload_json, created_at
               FROM webrtc_signals
               WHERE room_id = %s AND id > %s AND sender_id != %s
               ORDER BY id ASC""",
            (room_id, after_id, exclude_sender),
        )
    else:
        rows = fetch_all(
            """SELECT id, sender_role, sender_id, signal_type, payload_json, created_at
               FROM webrtc_signals
               WHERE room_id = %s AND id > %s
               ORDER BY id ASC""",
            (room_id, after_id),
        )

    signals = [
        {
            "id": r["id"],
            "sender_role": r["sender_role"],
            "sender_id": r["sender_id"],
            "signal_type": r["signal_type"],
            "payload": parse_json_field(r["payload_json"], {}),
            "created_at": str(r["created_at"]),
        }
        for r in rows
    ]
    return jsonify({"signals": signals})
