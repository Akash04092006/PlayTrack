-- PlayTrack Sample Seed Data
-- Run after schema.sql and triggers_views.sql

USE playtrack_db;

-- 1. Users (4 users)
INSERT INTO users (username, email, password_hash) VALUES
('aarav_m', 'aarav@playtrack.edu', '$2b$12$KIX9m2P1vQ8xR4nL7wZ3OeYh5sT6uV9wX1yZ2aB3cD4eF5gH6iJ7k'),
('diya_k',  'diya@playtrack.edu',  '$2b$12$LJM0n3Q2wR9yS5oM8xA4PfZi6tU7vW0xY2zA3bC4dE5fG6hI7jK8l'),
('rohan_s', 'rohan@playtrack.edu', '$2b$12$MKN1o4R3xS0zT6pN9yB5QgAj7uV8wX1yZ3aB4cD5eF6gH7iJ8kL9m'),
('meera_v', 'meera@playtrack.edu', '$2b$12$NLO2p5S4yT1aU7qO0zC6RhBk8vW9xY2zA4bC5dE6fG7hI8jK9lM0n');

-- 2. Artists (4 artists)
INSERT INTO artists (name, genre, country) VALUES
('Neon Horizon', 'Synthwave', 'USA'),
('Velvet Echo',  'Indie Rock', 'UK'),
('Kumo Beats',   'Lo-Fi Hip Hop', 'Japan'),
('Surya Pulse',  'Electronic', 'India');

-- 3. Albums (4 albums)
INSERT INTO albums (artist_id, title, release_year, cover_url) VALUES
(1, 'Midnight Grid',       2024, 'https://picsum.photos/seed/midnightgrid/400/400'),
(2, 'Paper Lanterns',      2023, 'https://picsum.photos/seed/paperlanterns/400/400'),
(3, 'Rainy Shibuya',       2025, 'https://picsum.photos/seed/rainyshibuya/400/400'),
(4, 'Monsoon Frequencies', 2024, 'https://picsum.photos/seed/monsoonfreq/400/400');

-- 4. Tracks (12 tracks)
INSERT INTO tracks (album_id, artist_id, title, duration_sec, audio_url) VALUES
(1, 1, 'Chrome Skyline',     215, 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3'),
(1, 1, 'Outrun the Dawn',    198, 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-2.mp3'),
(1, 1, 'Arcade Dreams',      230, 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-3.mp3'),
(2, 2, 'Silver Streetlights',242, 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-4.mp3'),
(2, 2, 'Glass Harbour',      205, 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-5.mp3'),
(2, 2, 'October Static',     189, 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-6.mp3'),
(3, 3, 'Late Night Ramen',   164, 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-7.mp3'),
(3, 3, 'Subway Window',      178, 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-8.mp3'),
(3, 3, 'Matcha & Vinyl',     152, 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-9.mp3'),
(4, 4, 'Deccan Drift',       224, 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-10.mp3'),
(4, 4, 'Solar Tabla',        210, 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-11.mp3'),
(4, 4, 'Coastal Reverb',     236, 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-12.mp3');

-- 5. Playlists (4 playlists owned by different users)
INSERT INTO playlists (owner_id, title, description, is_public) VALUES
(1, 'Late Night Coding',  'Synthwave and lo-fi tracks for deep focus.', TRUE),
(2, 'Indie Morning Walk', 'Warm indie rock favorites to start the day.', TRUE),
(3, 'Electronic Drive',   'High-energy electronic and synthwave mixes.', TRUE),
(4, 'Private Study Mix',  'Personal chill beats for exam prep.', FALSE);

-- 6. Playlist Tracks
INSERT INTO playlist_tracks (playlist_id, track_id) VALUES
(1, 1), (1, 2), (1, 7), (1, 8),
(2, 4), (2, 5), (2, 6),
(3, 3), (3, 10), (3, 11), (3, 12),
(4, 7), (4, 8), (4, 9);

-- 7. Streaming Logs (15 records, including guest plays with user_id = NULL)
INSERT INTO streaming_logs (user_id, track_id, duration_listened_sec) VALUES
(1, 1, 215),
(1, 1, 200),
(1, 2, 198),
(1, 7, 164),
(2, 4, 242),
(2, 5, 205),
(2, 4, 180),
(3, 10, 224),
(3, 11, 210),
(3, 12, 236),
(3, 1, 150),
(4, 7, 164),
(4, 9, 152),
(NULL, 1, 120),
(NULL, 10, 95);

