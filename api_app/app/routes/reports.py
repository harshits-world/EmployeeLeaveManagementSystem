import csv
import io

from flask import Blueprint, jsonify, request, Response
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import or_

from api_app.app.models import db, Employee, LeaveRequest
from api_app.app.routes.leaves import admin_required, current_employee

reports_bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@reports_bp.route("/leaves", methods=["GET"])
@jwt_required()
def search_leaves():
    user = current_employee()

    if not user:
        return jsonify({"error": "User not found"}), 401

    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip().lower()

    try:
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 10))
    except ValueError:
        return jsonify({"error": "Invalid pagination values"}), 400

    if page < 1 or per_page < 1:
        return jsonify({"error": "Pagination values must be positive"}), 400

    per_page = min(per_page, 50)

    if status and status not in {
        "pending", "approved", "rejected", "cancelled"
    }:
        return jsonify({"error": "Invalid status"}), 400

    query = LeaveRequest.query.join(Employee)

    if user.role != "admin":
        query = query.filter(LeaveRequest.employee_id == user.id)

    if search:
        term = "%{}%".format(search)

        query = query.filter(
            or_(
                Employee.name.ilike(term),
                LeaveRequest.leave_type.ilike(term),
                LeaveRequest.reason.ilike(term)
            )
        )

    if status:
        query = query.filter(LeaveRequest.status == status)

    pagination = query.order_by(
        LeaveRequest.created_at.desc(),
        LeaveRequest.id.desc()
    ).paginate(
        page=page,
        per_page=per_page,
        error_out=False
    )

    return jsonify({
        "leaves": [leave.to_dict() for leave in pagination.items],
        "total": pagination.total,
        "page": page,
        "per_page": per_page,
        "pages": pagination.pages,
        "has_next": pagination.has_next,
        "has_prev": pagination.has_prev
    })


@reports_bp.route("/export", methods=["GET"])
@admin_required
def export_leaves():
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Request ID",
        "Employee",
        "Email",
        "Leave Type",
        "Start Date",
        "End Date",
        "Reason",
        "Status",
        "Admin Comment"
    ])

    leaves = LeaveRequest.query.order_by(
        LeaveRequest.id.desc()
    ).all()

    for leave in leaves:
        writer.writerow([
            leave.id,
            leave.employee.name,
            leave.employee.email,
            leave.leave_type,
            leave.start_date.isoformat(),
            leave.end_date.isoformat(),
            leave.reason,
            leave.status,
            leave.admin_comment or ""
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=leave_report.csv"
        }
    )
