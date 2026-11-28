#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
command -v tesseract >/dev/null || printf '%s\n' 'Attention : installer Tesseract et les langues fra + eng pour utiliser OCR.'
printf '%s\n' 'Ouvrez http://127.0.0.1:8000 dans le navigateur.'
exec .venv/bin/python app.py
