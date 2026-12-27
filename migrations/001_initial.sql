-- Copyright © Devin B. Royal. All Rights Reserved.
-- Website Uptime Monitoring Platform Initial Migration
CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE, email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS monitored_sites (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, url TEXT NOT NULL UNIQUE, check_interval_minutes INTEGER DEFAULT 5, is_active BOOLEAN DEFAULT 1, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS checks (id INTEGER PRIMARY KEY AUTOINCREMENT, site_id INTEGER REFERENCES monitored_sites(id), checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, status_code INTEGER, response_time_ms INTEGER, is_up BOOLEAN DEFAULT 1, error_message TEXT);
CREATE TABLE IF NOT EXISTS incidents (id INTEGER PRIMARY KEY AUTOINCREMENT, site_id INTEGER REFERENCES monitored_sites(id), started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, resolved_at TIMESTAMP, description TEXT, is_resolved BOOLEAN DEFAULT 0);
CREATE TABLE IF NOT EXISTS alerts (id INTEGER PRIMARY KEY AUTOINCREMENT, site_id INTEGER REFERENCES monitored_sites(id), alert_type TEXT DEFAULT 'email', is_enabled BOOLEAN DEFAULT 1);
-- Copyright © Devin B. Royal. All Rights Reserved.
