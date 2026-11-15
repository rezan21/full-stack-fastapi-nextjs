#!/usr/bin/env bash
# Starts the development stack.
set -euo pipefail

export COMPOSE_FILE=infra/docker-compose.yml:infra/docker-compose.dev.yml
export COMPOSE_ENV_FILES=backend/.env

docker info >/dev/null 2>&1 || { echo "❌  Docker isn't running — start Docker Desktop and retry"; exit 1; }

[ -f backend/.env ] || sed "s/^SECRET_KEY=.*/SECRET_KEY=$(openssl rand -hex 32)/" backend/.env.example > backend/.env

bash scripts/install-hooks.sh

trap 'echo; echo "🛑  Stopping stack..."; kill "${watch_pid:-}" 2>/dev/null || true; docker compose down' INT

superuser=$(grep -E '^FIRST_SUPERUSER=' backend/.env | cut -d= -f2-)
password=$(grep -E '^FIRST_SUPERUSER_PASSWORD=' backend/.env | cut -d= -f2-)
project=$(docker compose config | sed -n 's/^name: //p')

# Prints the URL a compose service is published on.
svc_url() {
  local port
  port=$(docker compose port "$1" "$2" 2>/dev/null | tail -1)
  port=${port##*:}
  [ -z "$port" ] && return
  [ "$port" = "80" ] && echo "http://localhost" || echo "http://localhost:$port"
}

# Lists the published host ports that are already taken.
busy_ports() {
  local port holder
  for port in $(docker compose config | sed -n 's/^ *published: "\(.*\)"$/\1/p'); do
    (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null || continue
    holder=$(docker ps --filter "publish=$port" --format 'container {{.Names}}')
    [ -n "$holder" ] || holder=$(lsof -nP -iTCP:"$port" -sTCP:LISTEN 2>/dev/null | awk 'NR==2 {print $1 " (pid " $2 ")"}') || true
    echo "    $port → ${holder:-another process}"
  done
}

echo "🧹  Stopping any existing stack..."
pkill -f "compose -p $project watch" 2>/dev/null && sleep 1 || true
docker compose down

busy=$(busy_ports)
if [ -n "$busy" ]; then
  echo "❌  These ports are already in use:"
  echo "$busy"
  exit 1
fi

echo "🔨  Building images..."
docker compose build --quiet || {
  echo "⚠️   Build failed, retrying once..."
  docker compose build --quiet
}

echo "⏳  Starting stack (migrations run before the backend starts)..."
if ! docker compose up -d --wait --wait-timeout 120; then
  echo "❌  The stack didn't start:"
  docker compose ps
  docker compose logs --tail 40
  exit 1
fi

echo
echo "🚀  Stack is up with hot reload — press Ctrl+C to stop"
echo "    App        → $(svc_url proxy 80)"
echo "    API docs   → $(svc_url backend 8000)/docs"
echo "    Adminer    → $(svc_url adminer 8080)"
echo "    Mailpit    → $(svc_url mailpit 8025)"
echo "    Login      → ${superuser} / ${password}"
echo

docker compose -p "$project" watch --no-up &
watch_pid=$!

docker compose logs -f --tail 0
