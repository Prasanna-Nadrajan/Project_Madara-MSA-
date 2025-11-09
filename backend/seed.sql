USE music_db;

INSERT IGNORE INTO users (email, password_hash)
VALUES (
    'test@example.com',
    '$2b$12$4v.fYbM0c0LwuZ5N2L1iUu8G.f.vjM5bSgH.pP.1N.hFkM7.Y.wW2'
);