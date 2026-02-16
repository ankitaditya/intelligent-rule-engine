#!/usr/bin/env bash
#
# Docker Startup Script
# Convenience wrapper for managing Docker Compose services
#
# Usage:
#   ./docker-start.sh              # Start all services
#   ./docker-start.sh api          # Start API only
#   ./docker-start.sh stop         # Stop all services
#   ./docker-start.sh logs api     # View API logs
#

set -e

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# Configuration
COMPOSE_FILE="docker-compose.yml"
SERVICES=("cosmosdb" "redis" "fastapi" "celery-worker-1" "celery-worker-2" "flower")

# Functions
print_header() {
    echo -e "${BLUE}╔════════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${BLUE}║   AP Intelligent Rule Engine - Docker Service Manager         ║${NC}"
    echo -e "${BLUE}╚════════════════════════════════════════════════════════════════╝${NC}"
    echo
}

show_usage() {
    cat << EOF
Usage: ./docker-start.sh [COMMAND] [ARGS]

COMMANDS:
  up              Start all services in foreground
  start           Start all services in background
  stop            Stop all services
  restart         Restart all services
  status          Show status of all services
  logs [SERVICE]  View logs (optional: specific service)
  shell [SERVICE] Open shell in service container
  validate        Run setup validation
  clean           Stop and remove all containers/volumes
  
SERVICE SHORTCUTS:
  api             Start FastAPI only
  workers         Start workers only
  queue           Start Redis + Celery workers
  
EXAMPLES:
  ./docker-start.sh start          # Start in background
  ./docker-start.sh logs api       # View FastAPI logs
  ./docker-start.sh up             # Start in foreground (Ctrl+C to stop)
  ./docker-start.sh shell fastapi  # SSH into FastAPI container
  ./docker-start.sh validate       # Check Docker setup

EOF
}

check_docker() {
    if ! command -v docker &> /dev/null; then
        echo -e "${RED}✗ Docker is not installed${NC}"
        exit 1
    fi
    
    if ! docker ps > /dev/null 2>&1; then
        echo -e "${RED}✗ Docker daemon is not running${NC}"
        exit 1
    fi
}

check_compose_file() {
    if [ ! -f "$COMPOSE_FILE" ]; then
        echo -e "${RED}✗ $COMPOSE_FILE not found${NC}"
        exit 1
    fi
}

check_env_file() {
    if [ ! -f ".env" ]; then
        echo -e "${YELLOW}Creating .env from .env.example...${NC}"
        if [ -f ".env.example" ]; then
            cp .env.example .env
            echo -e "${GREEN}✓ .env created${NC}"
        else
            echo -e "${RED}✗ .env.example not found${NC}"
            exit 1
        fi
    fi
}

cmd_up() {
    echo -e "${BLUE}Starting all services in foreground...${NC}"
    echo -e "${YELLOW}(Press Ctrl+C to stop)${NC}"
    echo
    docker-compose up
}

cmd_start() {
    echo -e "${BLUE}Starting all services in background...${NC}"
    docker-compose up -d
    sleep 2
    cmd_status
    echo
    echo -e "${GREEN}Services started!${NC}"
    echo
    show_access_info
}

cmd_stop() {
    echo -e "${BLUE}Stopping all services...${NC}"
    docker-compose down
    echo -e "${GREEN}✓ Services stopped${NC}"
}

cmd_restart() {
    echo -e "${BLUE}Restarting all services...${NC}"
    docker-compose restart
    sleep 2
    cmd_status
    echo
    echo -e "${GREEN}✓ Services restarted${NC}"
}

cmd_status() {
    echo -e "${BLUE}Service Status:${NC}"
    echo "─────────────────────────────────────────────────────────────────"
    docker-compose ps
}

cmd_logs() {
    local service="${1:-}"
    if [ -n "$service" ]; then
        echo -e "${BLUE}Logs for $service (Ctrl+C to stop):${NC}"
        docker-compose logs -f "$service"
    else
        echo -e "${BLUE}Logs for all services (Ctrl+C to stop):${NC}"
        docker-compose logs -f
    fi
}

cmd_shell() {
    local service="${1:-fastapi}"
    echo -e "${BLUE}Opening shell in $service...${NC}"
    docker-compose exec "$service" bash
}

cmd_validate() {
    bash docker-validate.sh
}

cmd_clean() {
    echo -e "${RED}This will remove all containers and volumes!${NC}"
    read -p "Are you sure? (yes/no): " confirm
    if [ "$confirm" = "yes" ]; then
        echo -e "${BLUE}Cleaning up...${NC}"
        docker-compose down -v
        echo -e "${GREEN}✓ Cleanup complete${NC}"
    else
        echo "Cancelled."
    fi
}

cmd_api_only() {
    echo -e "${BLUE}Starting FastAPI only...${NC}"
    docker-compose up fastapi
}

cmd_workers_only() {
    echo -e "${BLUE}Starting workers (without FastAPI)...${NC}"
    docker-compose up -d redis celery-worker-1 celery-worker-2
    sleep 2
    cmd_status
    show_access_info
}

cmd_queue_only() {
    echo -e "${BLUE}Starting Redis + Celery workers...${NC}"
    docker-compose up -d redis celery-worker-1 celery-worker-2
    sleep 2
    cmd_status
    show_access_info
}

show_access_info() {
    echo -e "${GREEN}════════════════════════════════════════════════════════════════${NC}"
    echo -e "${GREEN}Access Information:${NC}"
    echo -e "${GREEN}════════════════════════════════════════════════════════════════${NC}"
    echo -e "${BLUE}FastAPI:${NC}     http://localhost:8001"
    echo -e "${BLUE}  Docs:       http://localhost:8001/docs"
    echo -e "${BLUE}  ReDoc:      http://localhost:8001/redoc"
    echo
    echo -e "${BLUE}Flower:${NC}      http://localhost:5555"
    echo
    echo -e "${BLUE}CosmosDB:${NC}    https://localhost:8081"
    echo -e "${BLUE}  (Accept SSL warning for local emulator)"
    echo
    echo -e "${BLUE}Redis:${NC}      localhost:6379"
}

# Main
main() {
    print_header
    
    check_docker
    check_compose_file
    check_env_file
    
    local command="${1:-start}"
    
    case "$command" in
        up|start)
            [ "$command" = "up" ] && cmd_up || cmd_start
            ;;
        stop)
            cmd_stop
            ;;
        restart)
            cmd_restart
            ;;
        status)
            cmd_status
            ;;
        logs)
            cmd_logs "$2"
            ;;
        shell)
            cmd_shell "$2"
            ;;
        validate)
            cmd_validate
            ;;
        clean)
            cmd_clean
            ;;
        api)
            cmd_api_only
            ;;
        workers)
            cmd_workers_only
            ;;
        queue)
            cmd_queue_only
            ;;
        -h|--help|help)
            show_usage
            ;;
        *)
            echo -e "${RED}Unknown command: $command${NC}"
            echo
            show_usage
            exit 1
            ;;
    esac
}

main "$@"
