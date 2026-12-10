#!/bin/bash
set -e
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    CREATE USER ai_user WITH PASSWORD '${AI_DB_PASSWORD:-localdev}';
    CREATE DATABASE ai_db OWNER ai_user;
EOSQL
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname ai_db \
    -c "CREATE EXTENSION IF NOT EXISTS vector;"
