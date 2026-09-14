#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ ! -f .env ]; then
  umask 077
  printf 'RUNNER_TOKEN=%s\nPORT=8765\nADMIN_TOKEN=\n' "$(openssl rand -hex 32)" > .env
fi
docker compose --profile build build
docker compose up -d web runner
printf 'LEANBENCHMARK: http://127.0.0.1:8765\n'
