"""Application factory: builds and wires together the Flask app."""
from flask import Flask, jsonify

from .config import load_config
from .database import close_db, init_db
from .errors import register_error_handlers
from .routes.auth_routes import auth_bp
from .routes.profile_routes import profile_bp


def create_app(overrides=None):
    app = Flask(__name__)
    app.config.update(load_config(overrides))
    app.json.sort_keys = False

    init_db(app.config["DATABASE_PATH"])
    app.teardown_appcontext(close_db)

    register_error_handlers(app)
    app.register_blueprint(auth_bp, url_prefix="/api/v1/auth")
    app.register_blueprint(profile_bp, url_prefix="/api/v1/profile")

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.after_request
    def security_headers(response):
        # Responses can contain tokens or personal data, so never cache them.
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    return app
