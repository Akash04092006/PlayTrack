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
  - `backend/app.py` — Flask app (`CORS(supports_credentials=True)`), `GET /api/health`, registers `auth_bp`
  - `backend/db.py` — `get_db_connection()`, `get_dict_cursor(conn)`, `init_db()` (executes `/database/*.sql`)
  - `backend/routes/auth.py` — `auth_bp` (`/api/auth`) and `@login_required` (`from routes.auth import login_required`)
  - `backend/requirements.txt`, `backend/.env.example`

### Auth Endpoints (`/api/auth/*`, session-cookie based)
- `POST /api/auth/register` — Body: `{username, email, password}` → `201` `{message, user: {user_id, username, email}}` (`409` on duplicate)
- `POST /api/auth/login` — Body: `{email, password}` → sets session (`user_id`, `username`, `email`), returns `200` `{message, user: {user_id, username, email}}` (`401` on invalid)
- `POST /api/auth/logout` — Clears session → `200` `{message}`
- `GET /api/auth/me` — Returns `200` `{user: {user_id, username, email}}` or `{user: null}`
- `GET /api/health` — Checks MySQL connection → `200` `{status: "ok", database: "connected"}`


