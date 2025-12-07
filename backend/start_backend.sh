#!/usr/bin/env bash
cd "$(dirname "$0")/app"
uvicorn app.main:app --reload --port 8000 --host 0.0.0.0
