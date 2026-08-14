#!/bin/sh
set -e

# Fix permissions on data and config directories if mounted as volumes
if [ -d "/app/data" ]; then
    chown -R appuser:appgroup /app/data /app/config 2>/dev/null || true
    chmod -R 777 /app/data 2>/dev/null || true
fi

# Step down from root to non-root appuser
if [ "$(id -u)" = '0' ]; then
    exec gosu appuser "$@"
fi

exec "$@"
