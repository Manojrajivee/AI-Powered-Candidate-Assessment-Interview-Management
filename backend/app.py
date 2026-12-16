"""Flask application entrypoint for MODULE 2: AI-Powered Candidate Assessment & Interview Management."""

from flask import Flask, jsonify
from flask_cors import CORS

from config import Config
from routes.ai_interview_routes import ai_interview_bp
from routes.auth_routes import auth_bp
from routes.candidate_routes import candidate_bp
from routes.coding_routes import coding_bp
from routes.evaluation_routes import evaluation_bp
from routes.integration_routes import integration_bp
from routes.mcq_routes import mcq_bp
from routes.video_interview_routes import video_bp


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)

    CORS(app, resources={r"/api/*": {"origins": "*"}})

    app.register_blueprint(auth_bp)
    app.register_blueprint(candidate_bp)
    app.register_blueprint(mcq_bp)
    app.register_blueprint(coding_bp)
    app.register_blueprint(ai_interview_bp)
    app.register_blueprint(video_bp)
    app.register_blueprint(evaluation_bp)
    app.register_blueprint(integration_bp)

    @app.get("/api/health")
    def health_check():
        return jsonify({
            "status": "ok",
            "module": "Module 2 - AI-Powered Candidate Assessment & Interview Management",
            "database_mode": "sqlite_fallback" if Config.USE_SQLITE_FALLBACK else "mysql",
            "judge0_configured": bool(Config.JUDGE0_API_KEY) or "rapidapi.com" not in Config.JUDGE0_API_URL,
            "gemini_configured": bool(Config.GEMINI_API_KEY),
        })

    return app


app = create_app()

if __name__ == "__main__":
    import os
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=True)
