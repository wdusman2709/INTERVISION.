#!/usr/bin/env bash
set -euo pipefail
python -m pip install -r requirements.txt
python database/seed.py
echo "INTERVISION setup complete."
