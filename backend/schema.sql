-- Presidency University - Campus Connect 3D
-- Database Schema (Compatible with PostgreSQL 15+ / PostGIS & SQLite)

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(64) NOT NULL UNIQUE,
    email VARCHAR(160) NOT NULL UNIQUE,
    full_name VARCHAR(120) NOT NULL,
    role VARCHAR(24) NOT NULL CHECK (role IN ('student', 'faculty', 'admin')),
    password_hash VARCHAR(255) NOT NULL,
    department VARCHAR(120),
    reg_no VARCHAR(64),
    is_active BOOLEAN NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS password_reset_tokens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash VARCHAR(64) NOT NULL UNIQUE,
    expires_at TIMESTAMP NOT NULL,
    used_at TIMESTAMP NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS campus_nodes (
    id VARCHAR(32) PRIMARY KEY,
    node_num INTEGER NOT NULL UNIQUE,
    name VARCHAR(140),
    category VARCHAR(48) NOT NULL DEFAULT 'junction',
    x_px DOUBLE PRECISION NOT NULL,
    y_px DOUBLE PRECISION NOT NULL,
    lat DOUBLE PRECISION,
    lon DOUBLE PRECISION,
    description TEXT NOT NULL DEFAULT '',
    accessibility_info TEXT NOT NULL DEFAULT 'Step-free access via paved pathway',
    is_accessible BOOLEAN NOT NULL DEFAULT 1,
    is_restricted BOOLEAN NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS buildings (
    id VARCHAR(32) PRIMARY KEY REFERENCES campus_nodes(id) ON DELETE CASCADE,
    name VARCHAR(140) NOT NULL,
    x_px DOUBLE PRECISION NOT NULL,
    y_px DOUBLE PRECISION NOT NULL,
    width_px DOUBLE PRECISION NOT NULL,
    height_px DOUBLE PRECISION NOT NULL,
    floors INTEGER NOT NULL DEFAULT 3,
    has_lift BOOLEAN NOT NULL DEFAULT 0,
    has_ramp BOOLEAN NOT NULL DEFAULT 1,
    description TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS parking_lots (
    id VARCHAR(32) PRIMARY KEY REFERENCES campus_nodes(id) ON DELETE CASCADE,
    x_px DOUBLE PRECISION NOT NULL,
    y_px DOUBLE PRECISION NOT NULL,
    width_px DOUBLE PRECISION NOT NULL,
    height_px DOUBLE PRECISION NOT NULL,
    vehicle_kind VARCHAR(16) NOT NULL CHECK (vehicle_kind IN ('bike', 'car')),
    fill_ratio DOUBLE PRECISION NOT NULL DEFAULT 0.55,
    capacity_label VARCHAR(80) NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS campus_edges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    edge_code VARCHAR(16) NOT NULL UNIQUE,
    source_id VARCHAR(32) NOT NULL REFERENCES campus_nodes(id) ON DELETE CASCADE,
    target_id VARCHAR(32) NOT NULL REFERENCES campus_nodes(id) ON DELETE CASCADE,
    distance_m INTEGER NOT NULL,
    pathway_type VARCHAR(8) NOT NULL DEFAULT 'r' CHECK (pathway_type IN ('ave', 'r', 'f')),
    road_name VARCHAR(120) NOT NULL DEFAULT 'Campus Road',
    is_one_way BOOLEAN NOT NULL DEFAULT 0,
    is_accessible BOOLEAN NOT NULL DEFAULT 1,
    is_closed BOOLEAN NOT NULL DEFAULT 0,
    maintenance_status VARCHAR(24) NOT NULL DEFAULT 'open'
        CHECK (maintenance_status IN ('open', 'damaged', 'maintenance', 'restricted')),
    restriction_note TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS road_damage_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    edge_id INTEGER NOT NULL REFERENCES campus_edges(id) ON DELETE CASCADE,
    severity VARCHAR(24) NOT NULL DEFAULT 'moderate' CHECK (severity IN ('minor', 'moderate', 'severe')),
    status VARCHAR(24) NOT NULL DEFAULT 'reported' CHECK (status IN ('reported', 'under_repair', 'restricted', 'repaired')),
    description TEXT NOT NULL,
    expected_reopen_date VARCHAR(32),
    reported_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS knowledge_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic_key VARCHAR(64) NOT NULL UNIQUE,
    node_id VARCHAR(32) REFERENCES campus_nodes(id) ON DELETE SET NULL,
    category VARCHAR(48) NOT NULL,
    title VARCHAR(180) NOT NULL,
    content_en TEXT NOT NULL,
    translations_json TEXT NOT NULL DEFAULT '{}',
    keywords TEXT NOT NULL DEFAULT '',
    is_faq BOOLEAN NOT NULL DEFAULT 1,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS navigation_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    role VARCHAR(24) NOT NULL DEFAULT 'visitor',
    source_id VARCHAR(32) NOT NULL,
    destination_id VARCHAR(32) NOT NULL,
    algorithm VARCHAR(24) NOT NULL,
    weight_mode VARCHAR(24) NOT NULL,
    distance_m INTEGER NOT NULL,
    duration_sec DOUBLE PRECISION NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS favorite_locations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    node_id VARCHAR(32) NOT NULL REFERENCES campus_nodes(id) ON DELETE CASCADE,
    label VARCHAR(120),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, node_id)
);

CREATE TABLE IF NOT EXISTS announcements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title VARCHAR(180) NOT NULL,
    body TEXT NOT NULL,
    target_role VARCHAR(24) NOT NULL DEFAULT 'all',
    priority VARCHAR(24) NOT NULL DEFAULT 'normal',
    created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS chatbot_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    role VARCHAR(24) NOT NULL DEFAULT 'visitor',
    language VARCHAR(8) NOT NULL DEFAULT 'en',
    query_text TEXT NOT NULL,
    detected_intent VARCHAR(48) NOT NULL,
    matched_node_ids VARCHAR(120) NOT NULL DEFAULT '',
    was_answered BOOLEAN NOT NULL DEFAULT 1,
    response_preview TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS unanswered_queries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    language VARCHAR(8) NOT NULL DEFAULT 'en',
    query_text TEXT NOT NULL,
    resolved BOOLEAN NOT NULL DEFAULT 0,
    admin_notes TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
