-- ============================================================
-- AI Resale Intelligence System — PostgreSQL Init Script
-- Run once to set up the database and user
-- Usage: psql -U postgres -f backend/init-db.sql
-- ============================================================

-- Create user (ignore error if exists)
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'resale_user') THEN
        CREATE USER resale_user WITH PASSWORD 'resale_pass';
    END IF;
END$$;

-- Create database (run separately if needed)
-- CREATE DATABASE resale_db;

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE resale_db TO resale_user;
GRANT ALL ON SCHEMA public TO resale_user;

-- Tables are auto-created by Spring Boot JPA (ddl-auto: update)
-- But here are the manual DDL statements for reference:

\c resale_db

-- Users table (managed by auth-service)
CREATE TABLE IF NOT EXISTS users (
    id          BIGSERIAL PRIMARY KEY,
    email       VARCHAR(255) UNIQUE NOT NULL,
    password    VARCHAR(255) NOT NULL,
    name        VARCHAR(255) NOT NULL,
    role        VARCHAR(20) NOT NULL DEFAULT 'BUYER',
    is_active   BOOLEAN NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMP DEFAULT NOW()
);

-- Products table (managed by product-service)
CREATE TABLE IF NOT EXISTS products (
    id              BIGSERIAL PRIMARY KEY,
    brand           VARCHAR(255) NOT NULL,
    model           VARCHAR(255) NOT NULL,
    category        VARCHAR(100) NOT NULL,
    usage_years     DOUBLE PRECISION DEFAULT 0,
    condition       VARCHAR(50),
    image_path      VARCHAR(500),
    suggested_price NUMERIC(10, 2),
    damage_score    DOUBLE PRECISION,
    quality_rating  VARCHAR(50),
    seller_id       BIGINT,
    status          VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    description     TEXT,
    created_at      TIMESTAMP DEFAULT NOW(),
    updated_at      TIMESTAMP DEFAULT NOW()
);

-- Price predictions table (managed by pricing-service)
CREATE TABLE IF NOT EXISTS price_predictions (
    id               BIGSERIAL PRIMARY KEY,
    product_id       BIGINT NOT NULL,
    predicted_price  NUMERIC(10, 2) NOT NULL,
    damage_score     DOUBLE PRECISION,
    quality_rating   VARCHAR(50),
    confidence_score DOUBLE PRECISION,
    market_trend     VARCHAR(100),
    ml_provider      VARCHAR(50),
    created_at       TIMESTAMP DEFAULT NOW()
);

-- Audit logs table (managed by admin-service)
CREATE TABLE IF NOT EXISTS audit_logs (
    id          BIGSERIAL PRIMARY KEY,
    admin_id    BIGINT,
    action      VARCHAR(100) NOT NULL,
    target_type VARCHAR(50),
    target_id   BIGINT,
    details     TEXT,
    created_at  TIMESTAMP DEFAULT NOW()
);

-- Grant table permissions
GRANT ALL ON ALL TABLES IN SCHEMA public TO resale_user;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO resale_user;
GRANT ALL ON ALL FUNCTIONS IN SCHEMA public TO resale_user;

SELECT 'Database initialized successfully!' AS status;
