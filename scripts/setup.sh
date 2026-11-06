#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ ! -f .env ]; then
  umask 077
  printf 'RUNNER_TOKEN=%s\nPORT=18765\nADMIN_TOKEN=\n' "$(openssl rand -hex 32)" > .env
fi
docker compose --profile build build
docker compose up -d web runner
printf 'LEANBENCHMARK: http://127.0.0.1:18765\n'
