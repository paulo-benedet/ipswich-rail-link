#!/bin/bash
set -e
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

if [ ! -x .venv/bin/python ]; then
    if command -v python3.12 >/dev/null; then
        python3.12 -m venv .venv
    else
        python3 -m venv .venv
    fi
fi

if ! .venv/bin/python -c 'import django; raise SystemExit(django.VERSION[:2] != (5, 2))' 2>/dev/null; then
    .venv/bin/python -m pip install --disable-pip-version-check -r requirements.txt
fi
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_demo

printf '\nOpen http://127.0.0.1:8000/ in your browser. Keep this window open.\n\n'
exec .venv/bin/python manage.py runserver 127.0.0.1:8000 --noreload
