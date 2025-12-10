from flask import Flask, render_template, jsonify, request

from . import config
from .routes.state_routes import state_bp
from .routes.replication_routes import replication_bp


def create_app() -> Flask:
    app = Flask(__name__)

    app.register_blueprint(state_bp)
    app.register_blueprint(replication_bp)

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/api/replication-mode", methods=["GET", "POST"])
    def api_replication_mode():
        if request.method == "GET":
            return jsonify({"mode": config.get_replication_mode()})

        data = request.get_json(silent=True) or {}
        mode = str(data.get("mode", "")).upper()

        if mode not in config.VALID_MODES:
            return jsonify({"error": "invalid mode"}), 400

        config.set_replication_mode(mode)
        return jsonify({"ok": True, "mode": config.get_replication_mode()})

    return app
