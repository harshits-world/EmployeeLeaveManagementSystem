import os
import logging
from logging.handlers import RotatingFileHandler

from flask import Flask, jsonify
from flask_jwt_extended import JWTManager
from flask_caching import Cache

from api_app.app.config import Config
from api_app.app.models import db

jwt = JWTManager()
cache = Cache()


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    jwt.init_app(app)
    cache.init_app(app)

    from api_app.app.routes.auth import auth_bp
    from api_app.app.routes.leaves import leaves_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(leaves_bp)

    from api_app.app.routes.reports import reports_bp
    app.register_blueprint(reports_bp)

    if not app.config.get("TESTING"):
        os.makedirs("logs", exist_ok=True)

        handler = RotatingFileHandler(
            "logs/api.log",
            maxBytes=1000000,
            backupCount=3
        )

        handler.setFormatter(logging.Formatter(
            "%(asctime)s %(levelname)s %(message)s"
        ))

        handler.setLevel(logging.INFO)

        app.logger.addHandler(handler)
        app.logger.setLevel(logging.INFO)

    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({
            "status": "ok",
            "service": "Employee Leave Management API"
        })

    return app
