from functools import wraps
from flask import Blueprint, jsonify, request, session
import mysql.connector
from werkzeug.security import check_password_hash, generate_password_hash

from db import get_db_connection

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def login_required(f):
    """Decorator that ensures a valid user_id exists in the Flask session."""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify({"error": "Authentication required"}), 401
        return f(*args, **kwargs)

    return decorated_function


def _verify_password(stored_hash: str, password: str) -> bool:
    """Verify Werkzeug hash, with plain-text fallback for seeded dummy accounts."""
    try:
        if check_password_hash(stored_hash, password):
            return True
    except ValueError:
        pass
    return stored_hash == password


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""

    if not username or not email or not password:
        return jsonify({"error": "username, email, and password are required"}), 400

    password_hash = generate_password_hash(password)
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (%s, %s, %s)",
            (username, email, password_hash),
        )
        conn.commit()
        user_id = cursor.lastrowid
        cursor.close()
        return (
            jsonify(
                {
                    "message": "User registered successfully",
                    "user": {
                        "user_id": user_id,
                        "username": username,
                        "email": email,
                    },
                }
            ),
            201,
        )
    except mysql.connector.IntegrityError:
        conn.rollback()
        return jsonify({"error": "Username or email already exists"}), 409
    finally:
        conn.close()


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"error": "email and password are required"}), 400

    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT user_id, username, email, password_hash FROM users WHERE email = %s",
            (email,),
        )
        user = cursor.fetchone()
        cursor.close()
    finally:
        conn.close()

    if not user or not _verify_password(user["password_hash"], password):
        return jsonify({"error": "Invalid email or password"}), 401

    session["user_id"] = user["user_id"]
    session["username"] = user["username"]
    session["email"] = user["email"]

    return (
        jsonify(
            {
                "message": "Login successful",
                "user": {
                    "user_id": user["user_id"],
                    "username": user["username"],
                    "email": user["email"],
                },
            }
        ),
        200,
    )


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logged out successfully"}), 200


@auth_bp.route("/me", methods=["GET"])
def me():
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"user": None}), 200

    return (
        jsonify(
            {
                "user": {
                    "user_id": user_id,
                    "username": session.get("username"),
                    "email": session.get("email"),
                }
            }
        ),
        200,
    )

