from flask import Blueprint, jsonify, request, session
import mysql.connector

from db import get_db_connection, get_dict_cursor

streams_bp = Blueprint("streams", __name__, url_prefix="/api")


@streams_bp.route("/tracks", methods=["GET"])
def list_tracks():
    """Return all tracks joined with artist and album metadata."""
    conn = get_db_connection()
    try:
        cursor = get_dict_cursor(conn)
        cursor.execute(
            """
            SELECT
                t.track_id,
                t.title,
                t.duration_sec,
                t.play_count,
                t.audio_url,
                a.artist_id,
                a.name AS artist_name,
                a.genre,
                al.album_id,
                al.title AS album_title,
                al.release_year,
                al.cover_url
            FROM tracks t
            INNER JOIN artists a ON t.artist_id = a.artist_id
            INNER JOIN albums al ON t.album_id = al.album_id
            ORDER BY t.track_id ASC
            """
        )
        tracks = cursor.fetchall()
        cursor.close()
        return jsonify({"tracks": tracks}), 200
    finally:
        conn.close()


@streams_bp.route("/streams", methods=["GET"])
def list_recent_streams():
    """Return the 20 most recent streaming logs with track, artist, and listener info."""
    conn = get_db_connection()
    try:
        cursor = get_dict_cursor(conn)
        cursor.execute(
            """
            SELECT
                sl.stream_id,
                sl.user_id,
                COALESCE(u.username, 'Guest') AS listener,
                sl.track_id,
                t.title AS track_title,
                a.name AS artist_name,
                sl.played_at,
                sl.duration_listened_sec
            FROM streaming_logs sl
            INNER JOIN tracks t ON sl.track_id = t.track_id
            INNER JOIN artists a ON t.artist_id = a.artist_id
            LEFT JOIN users u ON sl.user_id = u.user_id
            ORDER BY sl.played_at DESC, sl.stream_id DESC
            LIMIT 20
            """
        )
        streams = cursor.fetchall()
        cursor.close()
        return jsonify({"streams": streams}), 200
    finally:
        conn.close()


@streams_bp.route("/stream", methods=["POST"])
def log_stream():
    """Log a stream for a logged-in user or guest and return the updated play_count."""
    data = request.get_json(silent=True) or {}
    track_id = data.get("track_id")
    duration_listened_sec = data.get("duration_listened_sec", 0)

    if track_id is None:
        return jsonify({"error": "track_id is required"}), 400

    try:
        track_id = int(track_id)
        duration_listened_sec = max(0, int(duration_listened_sec))
    except (TypeError, ValueError):
        return jsonify({"error": "track_id and duration_listened_sec must be integers"}), 400

    user_id = session.get("user_id")
    conn = get_db_connection()
    try:
        cursor = get_dict_cursor(conn)
        cursor.execute(
            """
            INSERT INTO streaming_logs (user_id, track_id, duration_listened_sec)
            VALUES (%s, %s, %s)
            """,
            (user_id, track_id, duration_listened_sec),
        )
        conn.commit()
        stream_id = cursor.lastrowid

        cursor.execute(
            "SELECT play_count FROM tracks WHERE track_id = %s",
            (track_id,),
        )
        track = cursor.fetchone()
        cursor.close()

        return (
            jsonify(
                {
                    "message": "Stream logged successfully",
                    "stream_id": stream_id,
                    "track_id": track_id,
                    "play_count": track["play_count"] if track else None,
                }
            ),
            201,
        )
    except mysql.connector.IntegrityError:
        conn.rollback()
        return jsonify({"error": "Track not found"}), 404
    finally:
        conn.close()

