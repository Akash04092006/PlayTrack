import os
from pathlib import Path
from dotenv import load_dotenv
from flask import Flask, jsonify
from flask_cors import CORS

from db import get_db_connection
from routes.auth import auth_bp

load_dotenv(Path(__file__).resolve().parent / ".env")

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-key")

CORS(app, supports_credentials=True)

app.register_blueprint(auth_bp)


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

