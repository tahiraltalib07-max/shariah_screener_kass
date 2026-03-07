#!/bin/bash
export NODE_OPTIONS="--max-old-space-size=384"
export NEXT_TELEMETRY_DISABLED=1

echo "Building Next.js app..."
node node_modules/.bin/next build

if [ $? -ne 0 ]; then
  echo "Build failed, retrying in 5 seconds..."
  sleep 5
  exec "$0"
fi

echo "Starting production server..."
while true; do
  node node_modules/.bin/next start -p 5000 -H 0.0.0.0
  EXIT_CODE=$?
  echo "Server exited with code $EXIT_CODE, restarting in 2 seconds..."
  sleep 2
done
