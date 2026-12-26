#!/bin/sh
# Sets FLYOVER up in this folder (first time about two minutes) and opens the website: sh start.sh
set -e
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || python3 -m venv .venv
echo "Getting the libraries ready. The first time this takes a minute or two."
.venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt
exec .venv/bin/python -m flyover serve --open
