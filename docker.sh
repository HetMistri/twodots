#!/usr/bin/env bash
#
# docker.sh — local DEVELOPMENT-ONLY Docker Compose helper for Twodots.
# NOT for production. `down` / `down-v` can remove containers and, with -v,
# volumes/data. Use with care.
#
set -eo pipefail

COMPOSE_FILE="${COMPOSE_FILE:-docker-compose.yml}"
dc() { docker compose -f "$COMPOSE_FILE" "$@"; }

usage() {
  cat <<'EOF'
Twodots dev docker helper (local only)

Usage: ./docker.sh <command> [service...] [options]

Commands:
  start [services...]        Start all (or given) services in background
  stop  [services...]        Stop services (keep containers/volumes)
  restart [services...]      Restart services; add --rebuild to rebuild first
  build  [services...]       Build images
  pull  [services...]        Pull latest images
  ps                         List running containers (pretty table)
  ps-a                       List all containers (incl. stopped)
  ps-health                  Show service health status
  logs   [service]           Show last log lines (default 100; all if omitted)
  logs-f  [service]          Follow logs (all if omitted)
  exec   <service> [cmd...]  Run a command in a service (default: sh)
  down                       Stop + remove containers/networks (keep volumes)
  down-v                     Stop + remove containers/networks/VOLUMES (deletes data!)
  clean                      Remove stopped containers, unused networks, dangling images
  help                       Show this help

Options:
  --rebuild, -b              Rebuild images before start/restart
  --follow, -f               Follow logs
  --tail N                   Log lines for `logs` (default 100)

Examples:
  ./docker.sh start
  ./docker.sh start api client
  ./docker.sh logs api
  ./docker.sh logs-f api
  ./docker.sh exec api bash
  ./docker.sh restart --rebuild
  ./docker.sh down-v
EOF
}

cmd="${1:-help}"
shift || true

rebuild=0
follow=0
tail=100
services=()
while [ $# -gt 0 ]; do
  case "$1" in
    --rebuild|-b) rebuild=1; shift ;;
    --follow|-f) follow=1; shift ;;
    --tail) tail="${2:-100}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) services+=("$1"); shift ;;
  esac
done

svc=("${services[@]}")

show_logs() {
  local mode="$1"
  if [ "${#svc[@]}" -gt 0 ]; then
    if [ "$mode" = "follow" ]; then
      dc logs -f --tail="$tail" "${svc[@]}"
    else
      dc logs --tail="$tail" "${svc[@]}"
    fi
  else
    if [ "$mode" = "follow" ]; then
      dc logs -f --tail="$tail"
    else
      dc logs --tail="$tail"
    fi
  fi
}

case "$cmd" in
  start)
    if [ "$rebuild" -eq 1 ]; then dc build "${svc[@]}"; fi
    dc up -d "${svc[@]}"
    ;;
  stop)
    dc stop "${svc[@]}"
    ;;
  restart)
    if [ "$rebuild" -eq 1 ]; then dc build "${svc[@]}"; fi
    dc restart "${svc[@]}"
    ;;
  build)
    dc build "${svc[@]}"
    ;;
  pull)
    dc pull "${svc[@]}"
    ;;
  ps)
    docker ps --format 'table {{.ID}}\t{{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'
    ;;
  ps-a)
    docker ps -a --format 'table {{.ID}}\t{{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'
    ;;
  ps-health)
    dc ps
    ;;
  logs)
    show_logs tail
    ;;
  logs-f)
    show_logs follow
    ;;
  exec)
    if [ "${#svc[@]}" -eq 0 ]; then
      echo "error: exec requires a service name" >&2
      exit 1
    fi
    svc_name="${svc[0]}"
    if [ "${#svc[@]}" -gt 1 ]; then
      dc exec "$svc_name" "${svc[@]:1}"
    else
      dc exec "$svc_name" sh
    fi
    ;;
  down)
    dc down "${svc[@]}"
    ;;
  down-v)
    dc down -v "${svc[@]}"
    ;;
  clean)
    dc system prune -f
    dc volume prune -f
    ;;
  help|-h|--help)
    usage
    ;;
  *)
    echo "Unknown command: $cmd" >&2
    echo "Run './docker.sh help' for usage." >&2
    exit 1
    ;;
esac