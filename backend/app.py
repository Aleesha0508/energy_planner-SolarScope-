# backend/app.py

import re

from flask import Flask, jsonify, request
from flask_cors import CORS

# Import route blueprints
from backend.routes.prediction import prediction_bp
from backend.routes.surplus import surplus_bp
from backend.routes.p2p import p2p_bp


# Only pages served from this computer may use the API.
LOCAL_PAGE = r"^http://(localhost|127\.0\.0\.1)(:\d+)?$"


def create_app():
    app = Flask(__name__)
    CORS(app, origins=LOCAL_PAGE)

    @app.before_request
    def refuse_other_websites():
        # CORS hides answers from other sites but still runs their requests,
        # so without this any open web page could reset the data.
        origin = request.headers.get("Origin")
        if origin and not re.match(LOCAL_PAGE, origin):
            return jsonify({"error": "Requests from other websites are not allowed"}), 403

    # Register routes
    app.register_blueprint(prediction_bp, url_prefix="/api")
    app.register_blueprint(surplus_bp, url_prefix="/api")
    app.register_blueprint(p2p_bp, url_prefix="/api")

    @app.route("/")
    def health_check():
        return {
            "status": "running",
            "service": "SolarScope Backend"
        }

    return app


if __name__ == "__main__":
    app = create_app()
    # 5001, not 5000: on macOS port 5000 is used by AirPlay Receiver
    app.run(debug=True, port=5001)
