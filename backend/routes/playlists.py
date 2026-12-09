from flask import Blueprint, jsonify, request, session
import mysql.connector

from db import get_db_connection, get_dict_cursor
from routes.auth import login_required

playlists_bp = Blueprint("playlists", __name__, url_prefix="/api/playlists")


@playlists_bp.route("", methods=["GET"])
def list_playlists():
    """Return public playlists from vw_public_playlists, plus private ones for the logged-in owner."""
    user_id = session.get("user_id")
    conn = get_db_connection()
    try:
        cursor = get_dict_cursor(conn)
        cursor.execute(
            """
            SELECT
                playlist_id,
                title,
                description,
                owner_id,
                owner_username,
                total_tracks,
                created_at,
                TRUE AS is_public
            FROM vw_public_playlists
            """
        )
        playlists = cursor.fetchall()

        if user_id:
            cursor.execute(
                """
                SELECT
                    p.playlist_id,
                    p.title,
                    p.description,
                    p.owner_id,
                    u.username AS owner_username,
                    COUNT(pt.track_id) AS total_tracks,
                    p.created_at,
                    p.is_public
                FROM playlists p
                INNER JOIN users u ON p.owner_id = u.user_id
                LEFT JOIN playlist_tracks pt ON p.playlist_id = pt.playlist_id
                WHERE p.owner_id = %s AND p.is_public = FALSE
                GROUP BY p.playlist_id, p.title, p.description, p.owner_id, u.username, p.created_at, p.is_public
                ORDER BY p.created_at DESC
                """,
                (user_id,),
            )
            playlists.extend(cursor.fetchall())

        for pl in playlists:
            pl["is_public"] = bool(pl["is_public"])

        cursor.close()
        return jsonify({"playlists": playlists}), 200
    finally:
        conn.close()


@playlists_bp.route("/<int:playlist_id>", methods=["GET"])
def get_playlist(playlist_id: int):
    """Return playlist details and its ordered tracks."""
    conn = get_db_connection()
    try:
        cursor = get_dict_cursor(conn)
        cursor.execute(
            """
            SELECT
                p.playlist_id,
                p.title,
                p.description,
                p.owner_id,
                u.username AS owner_username,
                p.is_public,
                p.created_at
            FROM playlists p
            INNER JOIN users u ON p.owner_id = u.user_id
            WHERE p.playlist_id = %s
            """,
            (playlist_id,),
        )
        playlist = cursor.fetchone()

        if not playlist:
            cursor.close()
            return jsonify({"error": "Playlist not found"}), 404

        if not playlist["is_public"] and playlist["owner_id"] != session.get("user_id"):
            cursor.close()
            return jsonify({"error": "Not authorized to view this private playlist"}), 403

        playlist["is_public"] = bool(playlist["is_public"])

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
                al.cover_url,
                pt.added_at
            FROM playlist_tracks pt
            INNER JOIN tracks t ON pt.track_id = t.track_id
            INNER JOIN artists a ON t.artist_id = a.artist_id
            INNER JOIN albums al ON t.album_id = al.album_id
            WHERE pt.playlist_id = %s
            ORDER BY pt.added_at ASC, t.track_id ASC
            """,
            (playlist_id,),
        )
        tracks = cursor.fetchall()
        cursor.close()
        return jsonify({"playlist": playlist, "tracks": tracks}), 200
    finally:
        conn.close()


@playlists_bp.route("", methods=["POST"])
@login_required
def create_playlist():
    """Create a new playlist owned by the logged-in user."""
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    description = data.get("description")
    is_public = bool(data.get("is_public", True))

    if not title:
        return jsonify({"error": "Playlist title is required"}), 400

    owner_id = session["user_id"]
    conn = get_db_connection()
    try:
        cursor = get_dict_cursor(conn)
        cursor.execute(
            "INSERT INTO playlists (owner_id, title, description, is_public) VALUES (%s, %s, %s, %s)",
            (owner_id, title, description, is_public),
        )
        conn.commit()
        playlist_id = cursor.lastrowid
        cursor.close()
        return (
            jsonify(
                {
                    "message": "Playlist created successfully",
                    "playlist": {
                        "playlist_id": playlist_id,
                        "owner_id": owner_id,
                        "title": title,
                        "description": description,
                        "is_public": is_public,
                    },
                }
            ),
            201,
        )
    finally:
        conn.close()


@playlists_bp.route("/<int:playlist_id>", methods=["PUT"])
@login_required
def update_playlist(playlist_id: int):
    """Update a playlist strictly if owned by the logged-in user."""
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    description = data.get("description")
    is_public = bool(data.get("is_public", True))

    if not title:
        return jsonify({"error": "Playlist title is required"}), 400

    conn = get_db_connection()
    try:
        cursor = get_dict_cursor(conn)
        cursor.execute(
            """
            UPDATE playlists
            SET title = %s, description = %s, is_public = %s
            WHERE playlist_id = %s AND owner_id = %s
            """,
            (title, description, is_public, playlist_id, session["user_id"]),
        )
        if cursor.rowcount == 0:
            conn.rollback()
            cursor.close()
            return jsonify({"error": "Not authorized to modify this playlist"}), 403

        conn.commit()
        cursor.close()
        return (
            jsonify(
                {
                    "message": "Playlist updated successfully",
                    "playlist": {
                        "playlist_id": playlist_id,
                        "owner_id": session["user_id"],
                        "title": title,
                        "description": description,
                        "is_public": is_public,
                    },
                }
            ),
            200,
        )
    finally:
        conn.close()


@playlists_bp.route("/<int:playlist_id>", methods=["DELETE"])
@login_required
def delete_playlist(playlist_id: int):
    """Delete a playlist strictly if owned by the logged-in user."""
    conn = get_db_connection()
    try:
        cursor = get_dict_cursor(conn)
        cursor.execute(
            "DELETE FROM playlists WHERE playlist_id = %s AND owner_id = %s",
            (playlist_id, session["user_id"]),
        )
        if cursor.rowcount == 0:
            conn.rollback()
            cursor.close()
            return jsonify({"error": "Not authorized to modify this playlist"}), 403

        conn.commit()
        cursor.close()
        return jsonify({"message": "Playlist deleted successfully"}), 200
    finally:
        conn.close()


@playlists_bp.route("/<int:playlist_id>/tracks", methods=["POST"])
@login_required
def add_track_to_playlist(playlist_id: int):
    """Add a track to a playlist after verifying ownership."""
    data = request.get_json(silent=True) or {}
    track_id = data.get("track_id")

    if track_id is None:
        return jsonify({"error": "track_id is required"}), 400

    conn = get_db_connection()
    try:
        cursor = get_dict_cursor(conn)
        cursor.execute(
            "SELECT owner_id FROM playlists WHERE playlist_id = %s",
            (playlist_id,),
        )
        playlist = cursor.fetchone()
        if not playlist or playlist["owner_id"] != session["user_id"]:
            cursor.close()
            return jsonify({"error": "Not authorized to modify this playlist"}), 403

        cursor.execute(
            "INSERT INTO playlist_tracks (playlist_id, track_id) VALUES (%s, %s)",
            (playlist_id, track_id),
        )
        conn.commit()
        cursor.close()
        return (
            jsonify(
                {
                    "message": "Track added to playlist",
                    "playlist_id": playlist_id,
                    "track_id": track_id,
                }
            ),
            201,
        )
    except mysql.connector.IntegrityError as exc:
        conn.rollback()
        if exc.errno == 1062:
            return jsonify({"error": "Track already exists in this playlist"}), 409
        return jsonify({"error": "Invalid playlist or track reference"}), 404
    finally:
        conn.close()


@playlists_bp.route("/<int:playlist_id>/tracks/<int:track_id>", methods=["DELETE"])
@login_required
def remove_track_from_playlist(playlist_id: int, track_id: int):
    """Remove a track from a playlist after verifying ownership."""
    conn = get_db_connection()
    try:
        cursor = get_dict_cursor(conn)
        cursor.execute(
            "SELECT owner_id FROM playlists WHERE playlist_id = %s",
            (playlist_id,),
        )
        playlist = cursor.fetchone()
        if not playlist or playlist["owner_id"] != session["user_id"]:
            cursor.close()
            return jsonify({"error": "Not authorized to modify this playlist"}), 403

        cursor.execute(
            "DELETE FROM playlist_tracks WHERE playlist_id = %s AND track_id = %s",
            (playlist_id, track_id),
        )
        if cursor.rowcount == 0:
            conn.rollback()
            cursor.close()
            return jsonify({"error": "Track not found in playlist"}), 404

        conn.commit()
        cursor.close()
        return jsonify({"message": "Track removed from playlist"}), 200
    finally:
        conn.close()

