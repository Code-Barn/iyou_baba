#!/bin/sh
set -e

# Run database migrations
echo "==> Running database migrations..."
python manage.py migrate --noinput

# Run seed suite to ensure CC0 SVG and animated GIF essentials exist
echo "==> Verifying canonical sticker seed suite..."
python manage.py seed_stickers

# Execute container CMD (Gunicorn or user-supplied command)
echo "==> Starting server process..."
exec "$@"
