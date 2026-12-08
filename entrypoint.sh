#!/bin/sh
set -e

DB_HOST="${DATABASE_HOST:-host.docker.internal}"
DB_PORT="${DATABASE_PORT:-5432}"

echo "Verificando conexión a PostgreSQL externo en ${DB_HOST}:${DB_PORT}..."
python - <<'EOF'
import os, socket, time

host = os.environ.get("DATABASE_HOST", "host.docker.internal")
port = int(os.environ.get("DATABASE_PORT", "5432"))

for attempt in range(30):
    try:
        with socket.create_connection((host, port), timeout=2):
            print(f"PostgreSQL accesible en {host}:{port}.")
            break
    except OSError:
        time.sleep(1)
else:
    raise SystemExit(f"No se pudo conectar a PostgreSQL externo en {host}:{port}.")
EOF

if [ "${RUN_INIT_TASKS:-true}" = "true" ]; then
    python manage.py migrate --noinput
    python manage.py setup_roles
    python manage.py setup_admin_theme
    python manage.py collectstatic --noinput
    chmod -R a+rX /app/staticfiles /app/media
fi

exec "$@"
