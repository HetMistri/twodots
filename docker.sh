#!/usr/bin/env bash
#
# docker.sh — Local DEVELOPMENT-ONLY Docker Compose helper for Twodots.
#
# NOT FOR PRODUCTION.
#
# Safety:
#   - down removes project containers and networks but preserves volumes.
#   - down-v also removes project volumes and can permanently delete data.
#   - clean removes stopped project containers only.
#   - No automatic migrations are executed by start/restart.
#
# Usage:
#   ./docker.sh help
#
set -Eeuo pipefail

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

COMPOSE_FILE="${COMPOSE_FILE:-$SCRIPT_DIR/docker-compose.yml}"

DEFAULT_TAIL=100
LOG_TAIL="$DEFAULT_TAIL"

REBUILD=0
FOLLOW=0

SERVICES=()

# ---------------------------------------------------------------------------
# Output helpers
# ---------------------------------------------------------------------------

info() {
    printf '[INFO] %s\n' "$*"
}

warn() {
    printf '[WARN] %s\n' "$*" >&2
}

error() {
    printf '[ERROR] %s\n' "$*" >&2
}

die() {
    error "$*"
    exit 1
}

# ---------------------------------------------------------------------------
# Docker Compose wrapper
# ---------------------------------------------------------------------------

dc() {
    docker compose -f "$COMPOSE_FILE" "$@"
}

# ---------------------------------------------------------------------------
# Usage
# ---------------------------------------------------------------------------

usage() {
    cat <<'EOF'
Twodots Docker Development Helper
==================================

Usage:
  ./docker.sh <command> [service...] [options]

Lifecycle:
  start [services...]          Start services in background
  stop [services...]           Stop services without removing containers
  restart [services...]        Restart existing containers
  restart --rebuild [services...]
                               Rebuild and recreate selected services
  rebuild [services...]        Rebuild and recreate services
  down                         Stop and remove project containers/networks
  down-v                       Remove containers, networks AND volumes
  clean                        Remove stopped project containers only

Build:
  build [services...]          Build service images
  pull [services...]           Pull service images

Status:
  status                       Show Compose service status
  ps                           Alias for status
  ps-a                         Show all project containers

Logs:
  logs [service]               Show recent logs
  logs-f [service]             Follow logs
  logs [service] --follow      Follow logs
  logs [service] --tail N      Set number of log lines

Execution:
  exec <service> [command...]  Execute command in a running container
  shell <service>              Open a shell in a running container
  db-shell                     Open PostgreSQL shell

Django:
  django-check                 Run Django system checks
  migrate                      Apply Django migrations
  makemigrations               Generate Django migrations

Testing:
  backend-test                 Run backend tests
  frontend-test                Run frontend tests

General:
  help                         Show this help

Options:
  --rebuild, -b                Rebuild images before starting
  --follow, -f                 Follow logs
  --tail N                     Number of log lines (default: 100)
  -h, --help                   Show help

Examples:
  ./docker.sh start
  ./docker.sh start api db
  ./docker.sh start --rebuild api
  ./docker.sh status
  ./docker.sh logs api
  ./docker.sh logs-f api
  ./docker.sh logs api --tail 200
  ./docker.sh exec api python manage.py check
  ./docker.sh shell api
  ./docker.sh db-shell
  ./docker.sh migrate
  ./docker.sh backend-test
  ./docker.sh rebuild api
  ./docker.sh down

IMPORTANT:
  This script is intended for local development only.

  `down-v` permanently removes Compose project volumes.
  PostgreSQL data may be permanently lost.

  Migrations are never run automatically.
EOF
}

# ---------------------------------------------------------------------------
# Argument parsing
# ---------------------------------------------------------------------------

CMD="${1:-help}"

if [[ $# -gt 0 ]]; then
    shift
fi

while [[ $# -gt 0 ]]; do
    case "$1" in
        --rebuild|-b)
            REBUILD=1
            shift
            ;;

        --follow|-f)
            FOLLOW=1
            shift
            ;;

        --tail)
            [[ $# -ge 2 ]] || die "--tail requires a value"

            [[ "$2" =~ ^[0-9]+$ ]] ||
                die "--tail must be a non-negative integer"

            LOG_TAIL="$2"
            shift 2
            ;;

        -h|--help)
            usage
            exit 0
            ;;

        -*)
            die "Unknown option: $1"
            ;;

        *)
            SERVICES+=("$1")
            shift
            ;;
    esac
done

# ---------------------------------------------------------------------------
# Preflight checks
# ---------------------------------------------------------------------------

check_docker() {
    command -v docker >/dev/null 2>&1 ||
        die "Docker CLI is not installed."

    docker compose version >/dev/null 2>&1 ||
        die "Docker Compose plugin is unavailable."

    docker info >/dev/null 2>&1 ||
        die "Docker daemon is unavailable. Start Docker first."
}

check_compose_file() {
    [[ -f "$COMPOSE_FILE" ]] ||
        die "Compose file not found: $COMPOSE_FILE"

    dc config --quiet ||
        die "Invalid Docker Compose configuration."
}

check_environment() {
    check_docker
    check_compose_file
}

require_service() {
    [[ ${#SERVICES[@]} -gt 0 ]] ||
        die "This command requires a service name."
}

reject_services() {
    [[ ${#SERVICES[@]} -eq 0 ]] ||
        die "This command operates on the entire Compose project; services are not supported."
}

# ---------------------------------------------------------------------------
# Logs
# ---------------------------------------------------------------------------

show_logs() {
    local mode="$1"

    local args=(
        logs
        "--tail=$LOG_TAIL"
    )

    if [[ "$mode" == "follow" ]]; then
        args+=(-f)
    fi

    dc "${args[@]}" "${SERVICES[@]}"
}

# ---------------------------------------------------------------------------
# Execution helpers
# ---------------------------------------------------------------------------

run_exec() {
    require_service

    local service="${SERVICES[0]}"
    local command_args=("${SERVICES[@]:1}")

    if [[ ${#command_args[@]} -eq 0 ]]; then
        command_args=(sh)
    fi

    dc exec "$service" "${command_args[@]}"
}

run_shell() {
    require_service

    [[ ${#SERVICES[@]} -eq 1 ]] ||
        die "shell accepts exactly one service."

    local service="${SERVICES[0]}"

    if dc exec "$service" bash -c 'exit 0' >/dev/null 2>&1; then
        dc exec "$service" bash
    else
        dc exec "$service" sh
    fi
}

# ---------------------------------------------------------------------------
# Django helpers
# ---------------------------------------------------------------------------

django_command() {
    dc exec api python manage.py "$@"
}

# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

database_shell() {
    dc exec postgres sh -c \
        'exec psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
}

# ---------------------------------------------------------------------------
# Main command dispatcher
# ---------------------------------------------------------------------------

case "$CMD" in

    help|-h|--help)
        usage
        exit 0
        ;;

    start)
        check_environment

        if [[ "$REBUILD" -eq 1 ]]; then
            info "Building and starting services..."
            dc up -d --build "${SERVICES[@]}"
        else
            info "Starting services..."
            dc up -d "${SERVICES[@]}"
        fi
        ;;

    stop)
        check_environment
        info "Stopping services..."
        dc stop "${SERVICES[@]}"
        ;;

    restart)
        check_environment

        if [[ "$REBUILD" -eq 1 ]]; then
            info "Rebuilding and recreating services..."
            dc up -d --build --force-recreate "${SERVICES[@]}"
        else
            info "Restarting services..."
            dc restart "${SERVICES[@]}"
        fi
        ;;

    rebuild)
        check_environment
        info "Rebuilding and recreating services..."
        dc up -d --build --force-recreate "${SERVICES[@]}"
        ;;

    build)
        check_environment
        info "Building images..."
        dc build "${SERVICES[@]}"
        ;;

    pull)
        check_environment
        info "Pulling images..."
        dc pull "${SERVICES[@]}"
        ;;

    status|ps)
        check_environment
        dc ps
        ;;

    ps-a)
        check_environment
        dc ps -a
        ;;

    logs)
        check_environment

        if [[ "$FOLLOW" -eq 1 ]]; then
            show_logs follow
        else
            show_logs tail
        fi
        ;;

    logs-f)
        check_environment
        show_logs follow
        ;;

    exec)
        check_environment
        run_exec
        ;;

    shell)
        check_environment
        run_shell
        ;;

    db-shell)
        check_environment
        database_shell
        ;;

    django-check)
        check_environment
        info "Running Django system checks..."
        django_command check
        ;;

    migrate)
        check_environment
        warn "Applying database migrations..."
        django_command migrate
        ;;

    makemigrations)
        check_environment
        warn "Generating Django migrations..."
        django_command makemigrations
        ;;

    backend-test)
        check_environment
        info "Running backend tests..."
        django_command test
        ;;

    frontend-test)
        check_environment
        info "Running frontend tests..."
        dc exec client npm test
        ;;

    down)
        check_environment
        reject_services

        info "Stopping and removing project containers/networks..."
        dc down
        ;;

    down-v)
        check_environment
        reject_services

        warn "This will permanently delete Compose project volumes."
        warn "PostgreSQL data may be lost."

        read -r -p "Are you sure? Type 'yes' to continue: " confirmation

        [[ "$confirmation" == "yes" ]] ||
            die "Operation cancelled."

        dc down -v
        ;;

    clean)
        check_environment
        reject_services

        info "Removing stopped project containers..."
        dc rm -f

        ;;

    *)
        error "Unknown command: $CMD"
        echo
        echo "Run './docker.sh help' for usage."
        exit 1
        ;;

esac