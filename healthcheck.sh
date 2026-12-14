#!/bin/bash

URL="${BASE_URL:-http://localhost:8080}"

if curl -fsS --max-time 10 "$URL/" > /dev/null; then
    echo "$(date) - Server is working" >> healthcheck.log
else
    echo "$(date) - Server is unavailable" >> healthcheck.log
    exit 1
fi