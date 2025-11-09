-- Create database if it doesn't exist
CREATE DATABASE IF NOT EXISTS music_db;
USE music_db;

-- Drop tables if they exist to allow for a clean re-initialization
DROP TABLE IF EXISTS songs;
DROP TABLE IF EXISTS users;

-- Stores user login information
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- Stores metadata for uploaded songs
CREATE TABLE songs (
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    title VARCHAR(255) NOT NULL,
    artist VARCHAR(255),
    duration_seconds INTEGER, -- Not implemented in this prototype
    file_path VARCHAR(512) NOT NULL,  -- The relative filename in the uploads folder
    mime_type VARCHAR(128) NOT NULL,
    uploader_id INTEGER NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (uploader_id) REFERENCES users (id)
) ENGINE=InnoDB;

-- Indices for common lookups
-- Note: The UNIQUE constraint on 'email' already creates an index.
CREATE INDEX idx_songs_title ON songs (title);
CREATE INDEX idx_songs_artist ON songs (artist);
CREATE INDEX idx_songs_uploader_id ON songs (uploader_id);