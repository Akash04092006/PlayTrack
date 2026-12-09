# PlayTrack — Database Context (`playtrack_db`)

**Database Name:** `playtrack_db` (MySQL 8.0+, 3NF normalized, `ON DELETE CASCADE` on all foreign keys)
**SQL Execution Order:** `database/schema.sql` → `database/triggers_views.sql` → `database/seed.sql`

---

## Tables (7)

### 1. `users`
- `user_id` `INT AUTO_INCREMENT PRIMARY KEY`
- `username` `VARCHAR(50) NOT NULL UNIQUE`
- `email` `VARCHAR(100) NOT NULL UNIQUE`
- `password_hash` `VARCHAR(255) NOT NULL`
- `created_at` `TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP`

### 2. `artists`
- `artist_id` `INT AUTO_INCREMENT PRIMARY KEY`
- `name` `VARCHAR(100) NOT NULL`
- `genre` `VARCHAR(50) NOT NULL`
- `country` `VARCHAR(50) NOT NULL`

### 3. `albums`
- `album_id` `INT AUTO_INCREMENT PRIMARY KEY`
- `artist_id` `INT NOT NULL` (FK → `artists.artist_id`)
- `title` `VARCHAR(150) NOT NULL`
- `release_year` `INT NOT NULL`
- `cover_url` `VARCHAR(500) NULL`

### 4. `tracks`
- `track_id` `INT AUTO_INCREMENT PRIMARY KEY`
- `album_id` `INT NOT NULL` (FK → `albums.album_id`)
- `artist_id` `INT NOT NULL` (FK → `artists.artist_id`)
- `title` `VARCHAR(150) NOT NULL`
- `duration_sec` `INT NOT NULL`
- `play_count` `INT NOT NULL DEFAULT 0`
- `audio_url` `VARCHAR(500) NOT NULL`

### 5. `playlists`
- `playlist_id` `INT AUTO_INCREMENT PRIMARY KEY`
- `owner_id` `INT NOT NULL` (FK → `users.user_id`)
- `title` `VARCHAR(150) NOT NULL`
- `description` `TEXT NULL`
- `is_public` `BOOLEAN NOT NULL DEFAULT TRUE`
- `created_at` `TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP`

### 6. `playlist_tracks`
- `playlist_id` `INT NOT NULL` (PK, FK → `playlists.playlist_id`)
- `track_id` `INT NOT NULL` (PK, FK → `tracks.track_id`)
- `added_at` `TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP`

### 7. `streaming_logs`
- `stream_id` `INT AUTO_INCREMENT PRIMARY KEY`
- `user_id` `INT NULL` (FK → `users.user_id`; `NULL` for guest plays)
- `track_id` `INT NOT NULL` (FK → `tracks.track_id`)
- `played_at` `TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP`
- `duration_listened_sec` `INT NOT NULL DEFAULT 0`

---

## Trigger

- **`trg_increment_play_count`**: `AFTER INSERT ON streaming_logs` — increments `tracks.play_count` by `1` where `track_id = NEW.track_id`.

---

## Views (3)

1. **`vw_top_tracks`** — Joins `tracks`, `artists`, and `albums`, ordered by `play_count DESC, track_id ASC`.
   - Columns: `track_id`, `track_title`, `artist_id`, `artist_name`, `genre`, `album_id`, `album_title`, `release_year`, `cover_url`, `duration_sec`, `play_count`, `audio_url`
2. **`vw_user_listening_stats`** — Aggregates per-user listening activity from `users` and `streaming_logs`.
   - Columns: `user_id`, `username`, `total_streams`, `total_listening_minutes`, `favorite_genre`
3. **`vw_public_playlists`** — Lists public playlists (`is_public = TRUE`) with owner username and track count.
   - Columns: `playlist_id`, `title`, `description`, `owner_id`, `owner_username`, `total_tracks`, `created_at`

---

## Backend (`backend/`)

- **Structure:**
  - `backend/app.py` — Flask app (`CORS(supports_credentials=True)`), serves `../frontend` at `/`, registers all 4 blueprints, `GET /api/health`
  - `backend/db.py` — `get_db_connection()`, `get_dict_cursor(conn)`, `init_db()` (executes `/database/*.sql`)
  - `backend/routes/auth.py` — `auth_bp` (`/api/auth`) and `@login_required` (`from routes.auth import login_required`)
  - `backend/routes/playlists.py`, `backend/routes/streams.py`, `backend/routes/analytics.py`
  - `backend/requirements.txt`, `backend/.env.example`

### Auth & Health Endpoints
- `POST /api/auth/register` — `{username, email, password}` → `201` `{message, user: {user_id, username, email}}` (`409` duplicate)
- `POST /api/auth/login` — `{email, password}` → sets session, `200` `{message, user: {user_id, username, email}}` (`401` invalid)
- `POST /api/auth/logout` — `200` `{message}`
- `GET /api/auth/me` — `200` `{user: {user_id, username, email}}` or `{user: null}`
- `GET /api/health` — `200` `{status: "ok", database: "connected"}`

### Playlist Endpoints (`/api/playlists`)
- `GET /api/playlists` — Public; returns `{playlists: [{playlist_id, title, description, owner_id, owner_username, total_tracks, created_at, is_public}]}` (includes logged-in user's private playlists)
- `GET /api/playlists/<playlist_id>` — Public (private requires owner); returns `{playlist: {playlist_id, title, description, owner_id, owner_username, is_public, created_at}, tracks: [{track_id, title, duration_sec, play_count, audio_url, artist_id, artist_name, genre, album_id, album_title, cover_url, added_at}]}`
- `POST /api/playlists` — `@login_required`; `{title, description, is_public}` → `201` `{message, playlist}`
- `PUT /api/playlists/<playlist_id>` — `@login_required` (owner only, else `403`); `{title, description, is_public}` → `200` `{message, playlist}`
- `DELETE /api/playlists/<playlist_id>` — `@login_required` (owner only, else `403`) → `200` `{message}`
- `POST /api/playlists/<playlist_id>/tracks` — `@login_required` (owner only, else `403`); `{track_id}` → `201` `{message, playlist_id, track_id}` (`409` duplicate)
- `DELETE /api/playlists/<playlist_id>/tracks/<track_id>` — `@login_required` (owner only, else `403`) → `200` `{message}`

### Tracks, Streams & Analytics Endpoints
- `GET /api/tracks` — Public; returns `{tracks: [{track_id, title, duration_sec, play_count, audio_url, artist_id, artist_name, genre, album_id, album_title, release_year, cover_url}]}`
- `GET /api/streams` — Public; latest 20 streams `{streams: [{stream_id, user_id, listener, track_id, track_title, artist_name, played_at, duration_listened_sec}]}` (`listener` defaults to `'Guest'`)
- `POST /api/stream` — Public (user or guest); `{track_id, duration_listened_sec}` → `201` `{message, stream_id, track_id, play_count}`
- `GET /api/analytics` — Public; returns `{top_tracks, user_stats, genre_breakdown: [{genre, stream_count}], summary: {total_tracks, total_playlists, total_streams}}`


