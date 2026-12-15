-- server/init.sql
-- PostgreSQL initialization script for Twodots
-- Runs automatically on first container startup

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
CREATE EXTENSION IF NOT EXISTS "btree_gin";

-- Set timezone
SET timezone = 'UTC';

-- Create database if not exists (handled by POSTGRES_DB env var)
-- This script runs inside the target database

-- Performance settings for development
ALTER SYSTEM SET shared_preload_libraries = 'pg_stat_statements';
-- Note: Requires restart to take effect, set in postgresql.conf for persistence

-- Create indexes for common query patterns (will be created by Django migrations)
-- This is just a placeholder for any raw SQL needed before Django migrations