-- PlayTrack Triggers and Analytics Views

USE playtrack_db;

-- Trigger: Increment track play_count automatically after a stream is logged
DROP TRIGGER IF EXISTS trg_increment_play_count;

DELIMITER //
CREATE TRIGGER trg_increment_play_count
AFTER INSERT ON streaming_logs
FOR EACH ROW
BEGIN
    UPDATE tracks
    SET play_count = play_count + 1
    WHERE track_id = NEW.track_id;
END //
DELIMITER ;

-- View 1: Top Tracks (joins tracks, artists, and albums ordered by play_count DESC)
CREATE OR REPLACE VIEW vw_top_tracks AS
SELECT
    t.track_id,
    t.title AS track_title,
    a.artist_id,
    a.name AS artist_name,
    a.genre,
    al.album_id,
    al.title AS album_title,
    al.release_year,
    al.cover_url,
    t.duration_sec,
    t.play_count,
    t.audio_url
FROM tracks t
INNER JOIN artists a ON t.artist_id = a.artist_id
INNER JOIN albums al ON t.album_id = al.album_id
ORDER BY t.play_count DESC, t.track_id ASC;

-- View 2: User Listening Stats (total streams, total listening minutes, favorite genre per user)
CREATE OR REPLACE VIEW vw_user_listening_stats AS
SELECT
    u.user_id,
    u.username,
    COUNT(sl.stream_id) AS total_streams,
    ROUND(COALESCE(SUM(sl.duration_listened_sec), 0) / 60.0, 2) AS total_listening_minutes,
    (
        SELECT a2.genre
        FROM streaming_logs sl2
        INNER JOIN tracks t2 ON sl2.track_id = t2.track_id
        INNER JOIN artists a2 ON t2.artist_id = a2.artist_id
        WHERE sl2.user_id = u.user_id
        GROUP BY a2.genre
        ORDER BY COUNT(*) DESC, SUM(sl2.duration_listened_sec) DESC
        LIMIT 1
    ) AS favorite_genre
FROM users u
LEFT JOIN streaming_logs sl ON u.user_id = sl.user_id
GROUP BY u.user_id, u.username;

-- View 3: Public Playlists (joins playlists with users and counts total tracks)
CREATE OR REPLACE VIEW vw_public_playlists AS
SELECT
    p.playlist_id,
    p.title,
    p.description,
    p.owner_id,
    u.username AS owner_username,
    COUNT(pt.track_id) AS total_tracks,
    p.created_at
FROM playlists p
INNER JOIN users u ON p.owner_id = u.user_id
LEFT JOIN playlist_tracks pt ON p.playlist_id = pt.playlist_id
WHERE p.is_public = TRUE
GROUP BY p.playlist_id, p.title, p.description, p.owner_id, u.username, p.created_at
ORDER BY p.created_at DESC;

