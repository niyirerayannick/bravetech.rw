#!/bin/sh
set -eu

echo "Checking database configuration..."
python manage.py check --database default

echo "Waiting for the configured database..."
attempt=1
while ! python -c 'from django.db import connection; connection.ensure_connection()' >/dev/null 2>&1; do
    if [ "$attempt" -ge 30 ]; then
        echo "Unable to connect to the configured database after 30 attempts." >&2
        python -c 'from django.db import connection; connection.ensure_connection()'
        exit 1
    fi
    sleep 2
    attempt=$((attempt + 1))
done

python manage.py migrate --noinput
python manage.py collectstatic --noinput
exec "$@"
