from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from api_app.app.models import db, Employee

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}

    email = str(data.get("email", "")).strip().lower()
    password = data.get("password", "")

    if not email or not isinstance(password, str) or not password:
        return jsonify({"error": "Email and password are required"}), 400

    employee = Employee.query.filter_by(email=email).first()

    if not employee or not employee.check_password(password):
        return jsonify({"error": "Invalid email or password"}), 401

    token = create_access_token(identity=str(employee.id))

    return jsonify({
        "message": "Login successful",
        "access_token": token,
        "user": employee.to_dict()
    }), 200


@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def current_user():
    employee = db.session.get(Employee, int(get_jwt_identity()))

    if not employee:
        return jsonify({"error": "User not found"}), 404

    return jsonify({"user": employee.to_dict()}), 200
