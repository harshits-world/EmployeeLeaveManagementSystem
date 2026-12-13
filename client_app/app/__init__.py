from dotenv import load_dotenv
load_dotenv()

import os
import secrets
from datetime import timedelta

import requests
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, jsonify
)
from flask_session import Session
from cachelib.file import FileSystemCache
from flask_wtf.csrf import CSRFProtect, generate_csrf

sess = Session()
csrf = CSRFProtect()

API_BASE = "http://127.0.0.1:5000/api"


def create_app(test_config=None):
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static"
    )

    app.config.update(
        SECRET_KEY=os.environ.get(
            "CLIENT_SECRET_KEY", secrets.token_hex(32)
        ),
        SESSION_TYPE="cachelib",
        SESSION_CACHELIB=FileSystemCache(
            cache_dir=os.path.join(
                os.path.dirname(__file__), "..", "..", ".client_sessions"
            ),
            threshold=500
        ),
        SESSION_PERMANENT=False,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=2),
        WTF_CSRF_TIME_LIMIT=7200
    )

    if test_config:
        app.config.update(test_config)



    sess.init_app(app)
    csrf.init_app(app)

    def api_request(method, path, payload=None):
        token = session.get("access_token")

        if not token:
            return {"error": "Session expired"}, 401

        headers = {"Authorization": "Bearer " + token}

        try:
            response = requests.request(
                method,
                API_BASE + path,
                headers=headers,
                json=payload,
                timeout=10
            )

            try:
                data = response.json()
            except ValueError:
                data = {"error": "Invalid API response"}

            if response.status_code == 401:
                session.clear()

            return data, response.status_code

        except requests.RequestException:
            return {"error": "Backend API unavailable"}, 503

    @app.route("/")
    def index():
        if session.get("access_token"):
            return redirect(url_for("dashboard"))

        return redirect(url_for("login"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "GET":
            if session.get("access_token"):
                return redirect(url_for("dashboard"))

            return render_template("login.html", error=None)

        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        try:
            response = requests.post(
                API_BASE + "/auth/login",
                json={"email": email, "password": password},
                timeout=10
            )

            data = response.json()

        except (requests.RequestException, ValueError):
            return render_template(
                "login.html",
                error="Unable to connect to the backend API."
            ), 503

        if response.status_code != 200:
            return render_template(
                "login.html",
                error=data.get("error", "Login failed")
            ), 401

        session.clear()
        session["access_token"] = data["access_token"]
        session["user"] = data["user"]

        return redirect(url_for("dashboard"))

    @app.route("/dashboard")
    def dashboard():
        if not session.get("access_token"):
            return redirect(url_for("login"))

        data, status = api_request("GET", "/auth/me")

        if status != 200:
            return redirect(url_for("login"))

        session["user"] = data["user"]

        return render_template(
            "dashboard.html",
            user=data["user"]
        )

    @app.route("/logout", methods=["POST"])
    def logout():
        session.clear()
        return redirect(url_for("login"))

    @app.route("/client-api/<path:path>", methods=[
        "GET", "POST", "PUT", "PATCH", "DELETE"
    ])
    def proxy(path):
        if not session.get("access_token"):
            return jsonify({"error": "Not authenticated"}), 401

        if not path.startswith("leaves"):
            return jsonify({"error": "Endpoint not allowed"}), 404

        if path != "leaves" and not path.startswith("leaves/"):
            return jsonify({"error": "Endpoint not allowed"}), 404

        if request.method in ("POST", "PUT", "PATCH"):
            payload = request.get_json(silent=True)

            if not isinstance(payload, dict):
                return jsonify({"error": "JSON object required"}), 400
        else:
            payload = None

        query = request.query_string.decode()

        api_path = "/" + path

        if query:
            api_path += "?" + query

        data, status = api_request(
            request.method, api_path, payload
        )

        return jsonify(data), status


    @app.route("/client-api/reports/leaves")
    def client_search_leaves():
        query = request.query_string.decode()
        path = "/reports/leaves"

        if query:
            path += "?" + query

        data, status = api_request("GET", path)
        return jsonify(data), status

    @app.route("/client-api/reports/export")
    def client_export_leaves():
        from flask import Response

        user = session.get("user", {})

        if not session.get("access_token"):
            return jsonify({"error": "Not authenticated"}), 401

        if user.get("role") != "admin":
            return jsonify({"error": "Administrator access required"}), 403

        try:
            response = requests.get(
                API_BASE + "/reports/export",
                headers={
                    "Authorization":
                    "Bearer " + session["access_token"]
                },
                timeout=20
            )

            if response.status_code != 200:
                return jsonify({
                    "error": "Export failed"
                }), response.status_code

            return Response(
                response.content,
                mimetype="text/csv",
                headers={
                    "Content-Disposition":
                    "attachment; filename=leave_report.csv"
                }
            )

        except requests.RequestException:
            return jsonify({
                "error": "Backend unavailable"
            }), 503

    @app.context_processor
    def inject_csrf():
        return {"csrf_token": generate_csrf}

    return app
