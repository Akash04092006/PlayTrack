from flask import Blueprint, jsonify

from db import get_db_connection, get_dict_cursor

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


@analytics_bp.route("", methods=["GET"])
def get_analytics():
    """Return top tracks, user listening stats, genre breakdown, and summary counts."""
    conn = get_db_connection()
    try:
        cursor = get_dict_cursor(conn)

        cursor.execute("SELECT * FROM vw_top_tracks")
        top_tracks = cursor.fetchall()

        cursor.execute("SELECT * FROM vw_user_listening_stats")
        user_stats = cursor.fetchall()
        for row in user_stats:
            if row.get("total_listening_minutes") is not None:
                row["total_listening_minutes"] = float(row["total_listening_minutes"])

        cursor.execute(
            """
            SELECT a.genre, COUNT(sl.stream_id) AS stream_count
            FROM streaming_logs sl
            JOIN tracks t ON sl.track_id = t.track_id
            JOIN artists a ON t.artist_id = a.artist_id
            GROUP BY a.genre
            ORDER BY stream_count DESC
            """
        )
        genre_breakdown = cursor.fetchall()

        cursor.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM tracks) AS total_tracks,
                (SELECT COUNT(*) FROM playlists) AS total_playlists,
                (SELECT COUNT(*) FROM streaming_logs) AS total_streams
            """
        )
        summary = cursor.fetchone()
        cursor.close()

        return (
            jsonify(
                {
                    "top_tracks": top_tracks,
                    "user_stats": user_stats,
                    "genre_breakdown": genre_breakdown,
                    "summary": summary,
                }
            ),
            200,
        )
    finally:
        conn.close()

