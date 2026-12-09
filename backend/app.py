import os
from pathlib import Path
from dotenv import load_dotenv
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS

from db import get_db_connection
from routes.analytics import analytics_bp
from routes.auth import auth_bp
from routes.playlists import playlists_bp
from routes.streams import streams_bp

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"

load_dotenv(BASE_DIR / ".env")

app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-key")

CORS(app, supports_credentials=True)

app.register_blueprint(auth_bp)
app.register_blueprint(playlists_bp)
app.register_blueprint(streams_bp)
app.register_blueprint(analytics_bp)


@app.route("/", methods=["GET"])
def serve_index():
    """Serve the frontend entry page from ../frontend."""
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/health", methods=["GET"])
def health_check():
    """Verify Flask server and MySQL database connectivity."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT 1 AS ok")
        cursor.fetchone()
        cursor.close()
        conn.close()
        return jsonify({"status": "ok", "database": "connected"}), 200
    except Exception as exc:
        return jsonify({"status": "error", "database": str(exc)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
