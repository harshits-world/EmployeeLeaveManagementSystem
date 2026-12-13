from datetime import date, datetime
from functools import wraps

from flask import Blueprint, jsonify, request, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity

from api_app.app.models import db, Employee, LeaveRequest
from api_app.app import cache

leaves_bp = Blueprint("leaves", __name__, url_prefix="/api/leaves")

VALID_TYPES = {"casual", "sick", "earned", "unpaid"}
VALID_STATUSES = {"pending", "approved", "rejected", "cancelled"}


def current_employee():
    try:
        return db.session.get(Employee, int(get_jwt_identity()))
    except (TypeError, ValueError):
        return None


def admin_required(fn):
    @wraps(fn)
    @jwt_required()
    def wrapper(*args, **kwargs):
        user = current_employee()

        if not user:
            return jsonify({"error": "User not found"}), 401

        if user.role != "admin":
            return jsonify({"error": "Administrator access required"}), 403

        return fn(*args, **kwargs)

    return wrapper


def validate_leave(data):
    if not isinstance(data, dict):
        return None, "A JSON object is required"

    leave_type = data.get("leave_type")
    reason = data.get("reason")

    if not isinstance(leave_type, str) or leave_type not in VALID_TYPES:
        return None, "Invalid leave type"

    if not isinstance(reason, str) or not reason.strip():
        return None, "Reason is required"

    if len(reason.strip()) > 1000:
        return None, "Reason cannot exceed 1000 characters"

    try:
        start = date.fromisoformat(data["start_date"])
        end = date.fromisoformat(data["end_date"])
    except (KeyError, TypeError, ValueError):
        return None, "Dates must use YYYY-MM-DD format"

    if start > end:
        return None, "End date cannot be before start date"

    if start < date.today():
        return None, "Leave cannot start in the past"

    if (end - start).days > 365:
        return None, "Leave duration cannot exceed 366 days"

    return {
        "leave_type": leave_type,
        "start_date": start,
        "end_date": end,
        "reason": reason.strip()
    }, None


def invalidate_leave_cache():
    cache.clear()


@leaves_bp.route("", methods=["POST"])
@jwt_required()
def create_leave():
    user = current_employee()

    if not user:
        return jsonify({"error": "User not found"}), 401

    if user.role != "employee":
        return jsonify({"error": "Only employees can apply for leave"}), 403

    data, error = validate_leave(request.get_json(silent=True))

    if error:
        return jsonify({"error": error}), 400

    leave = LeaveRequest(employee_id=user.id, **data)

    db.session.add(leave)
    db.session.commit()
    invalidate_leave_cache()

    current_app.logger.info(
        "Leave %s created by employee %s", leave.id, user.id
    )

    return jsonify({
        "message": "Leave request submitted",
        "leave": leave.to_dict()
    }), 201


@leaves_bp.route("", methods=["GET"])
@jwt_required()
def list_leaves():
    user = current_employee()

    if not user:
        return jsonify({"error": "User not found"}), 401

    status = request.args.get("status", "").strip().lower()

    if status and status not in VALID_STATUSES:
        return jsonify({"error": "Invalid status filter"}), 400

    query = LeaveRequest.query

    if user.role != "admin":
        query = query.filter_by(employee_id=user.id)

    if status:
        query = query.filter_by(status=status)

    leaves = query.order_by(LeaveRequest.created_at.desc()).all()

    return jsonify({
        "count": len(leaves),
        "leaves": [leave.to_dict() for leave in leaves]
    }), 200


@leaves_bp.route("/<int:leave_id>", methods=["GET"])
@jwt_required()
def get_leave(leave_id):
    user = current_employee()

    if not user:
        return jsonify({"error": "User not found"}), 401

    leave = db.session.get(LeaveRequest, leave_id)

    if not leave:
        return jsonify({"error": "Leave request not found"}), 404

    if user.role != "admin" and leave.employee_id != user.id:
        return jsonify({"error": "Access denied"}), 403

    return jsonify({"leave": leave.to_dict()}), 200


@leaves_bp.route("/<int:leave_id>", methods=["PUT"])
@jwt_required()
def update_leave(leave_id):
    user = current_employee()

    if not user:
        return jsonify({"error": "User not found"}), 401

    leave = db.session.get(LeaveRequest, leave_id)

    if not leave:
        return jsonify({"error": "Leave request not found"}), 404

    if user.role != "employee" or leave.employee_id != user.id:
        return jsonify({"error": "Access denied"}), 403

    if leave.status != "pending":
        return jsonify({
            "error": "Only pending requests can be edited"
        }), 400

    data, error = validate_leave(request.get_json(silent=True))

    if error:
        return jsonify({"error": error}), 400

    for key, value in data.items():
        setattr(leave, key, value)

    db.session.commit()
    invalidate_leave_cache()

    current_app.logger.info(
        "Leave %s updated by employee %s", leave.id, user.id
    )

    return jsonify({
        "message": "Leave request updated",
        "leave": leave.to_dict()
    }), 200


@leaves_bp.route("/<int:leave_id>", methods=["DELETE"])
@jwt_required()
def cancel_leave(leave_id):
    user = current_employee()

    if not user:
        return jsonify({"error": "User not found"}), 401

    leave = db.session.get(LeaveRequest, leave_id)

    if not leave:
        return jsonify({"error": "Leave request not found"}), 404

    if user.role != "employee" or leave.employee_id != user.id:
        return jsonify({"error": "Access denied"}), 403

    if leave.status != "pending":
        return jsonify({
            "error": "Only pending requests can be cancelled"
        }), 400

    leave.status = "cancelled"

    db.session.commit()
    invalidate_leave_cache()

    current_app.logger.info(
        "Leave %s cancelled by employee %s", leave.id, user.id
    )

    return jsonify({
        "message": "Leave request cancelled",
        "leave": leave.to_dict()
    }), 200


@leaves_bp.route("/<int:leave_id>/decision", methods=["PATCH"])
@admin_required
def decide_leave(leave_id):
    leave = db.session.get(LeaveRequest, leave_id)

    if not leave:
        return jsonify({"error": "Leave request not found"}), 404

    if leave.status != "pending":
        return jsonify({
            "error": "Only pending requests can be reviewed"
        }), 400

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A JSON object is required"}), 400

    status = data.get("status")
    comment = data.get("admin_comment", "")

    if status not in {"approved", "rejected"}:
        return jsonify({
            "error": "Status must be approved or rejected"
        }), 400

    if not isinstance(comment, str) or len(comment) > 1000:
        return jsonify({"error": "Invalid administrator comment"}), 400

    leave.status = status
    leave.admin_comment = comment.strip()

    db.session.commit()
    invalidate_leave_cache()

    current_app.logger.info(
        "Leave %s %s by administrator %s",
        leave.id,
        status,
        get_jwt_identity()
    )

    return jsonify({
        "message": "Leave request " + status,
        "leave": leave.to_dict()
    }), 200


@leaves_bp.route("/statistics", methods=["GET"])
@jwt_required()
def leave_statistics():
    user = current_employee()

    if not user:
        return jsonify({"error": "User not found"}), 401

    cache_key = "leave_stats_user_{}".format(user.id)

    result = cache.get(cache_key)

    if result is not None:
        current_app.logger.info(
            "CACHE HIT: statistics for user %s", user.id
        )
        return jsonify(result), 200

    query = LeaveRequest.query

    if user.role != "admin":
        query = query.filter_by(employee_id=user.id)

    leaves = query.all()

    result = {
        "total": len(leaves),
        "pending": sum(x.status == "pending" for x in leaves),
        "approved": sum(x.status == "approved" for x in leaves),
        "rejected": sum(x.status == "rejected" for x in leaves),
        "cancelled": sum(x.status == "cancelled" for x in leaves)
    }

    cache.set(cache_key, result, timeout=60)

    current_app.logger.info(
        "CACHE MISS: statistics calculated for user %s", user.id
    )

    return jsonify(result), 200
