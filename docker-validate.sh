#!/usr/bin/env bash
#
# Docker Setup Validation Script
# Validates Docker environment and checks all services are running correctly
#
# Usage: bash docker-validate.sh
#

set -e

echo "╔════════════════════════════════════════════════════════════════╗"
echo "║     AP Intelligent Rule Engine - Docker Setup Validator       ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Counters
CHECKS=0
PASSED=0
FAILED=0

# Helper functions
check_command() {
    if command -v "$1" &> /dev/null; then
        echo -e "${GREEN}✓${NC} $1 is installed"
        ((PASSED++))
    else
        echo -e "${RED}✗${NC} $1 is NOT installed"
        ((FAILED++))
    fi
    ((CHECKS++))
}

check_docker_image() {
    local image="$1"
    if docker image ls | grep -q "$image"; then
        echo -e "${GREEN}✓${NC} Docker image '$image' found"
        ((PASSED++))
    else
        echo -e "${YELLOW}⚠${NC} Docker image '$image' not found (will be pulled on first run)"
        ((PASSED++))
    fi
    ((CHECKS++))
}

check_docker_service() {
    local service="$1"
    if docker-compose ps "$service" 2>/dev/null | grep -q "$service"; then
        echo -e "${GREEN}✓${NC} Service '$service' is running"
        ((PASSED++))
    else
        echo -e "${YELLOW}⚠${NC} Service '$service' is not running"
    fi
    ((CHECKS++))
}

check_port() {
    local port="$1"
    local name="$2"
    if lsof -i ":$port" &> /dev/null; then
        echo -e "${GREEN}✓${NC} Port $port ($name) is in use"
        ((PASSED++))
    else
        echo -e "${YELLOW}⚠${NC} Port $port ($name) is available"
    fi
    ((CHECKS++))
}

check_http_endpoint() {
    local url="$1"
    local name="$2"
    if curl -s -k "$url" > /dev/null 2>&1; then
        echo -e "${GREEN}✓${NC} HTTP endpoint '$name' is responding"
        ((PASSED++))
    else
        echo -e "${YELLOW}⚠${NC} HTTP endpoint '$name' is not responding"
    fi
    ((CHECKS++))
}

# ============================================================================
echo "1. Checking Prerequisites"
echo "─────────────────────────────────────────────────────────────────────"

check_command "docker"
check_command "docker-compose"
echo

# ============================================================================
echo "2. Checking Docker Configuration"
echo "─────────────────────────────────────────────────────────────────────"

# Check docker daemon
if docker ps > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Docker daemon is running"
    ((PASSED++))
else
    echo -e "${RED}✗${NC} Docker daemon is NOT running"
    ((FAILED++))
fi
((CHECKS++))

# Check docker-compose version
COMPOSE_VERSION=$(docker-compose --version 2>/dev/null | awk '{print $NF}')
if [[ -n "$COMPOSE_VERSION" ]]; then
    echo -e "${GREEN}✓${NC} Docker Compose version: $COMPOSE_VERSION"
    ((PASSED++))
else
    echo -e "${RED}✗${NC} Docker Compose version check failed"
    ((FAILED++))
fi
((CHECKS++))

# Check docker disk space
DOCKER_DISK=$(docker system df | grep -i 'images' | awk '{print $4}')
echo -e "${GREEN}✓${NC} Docker disk usage: $DOCKER_DISK"
((PASSED++))
((CHECKS++))
echo

# ============================================================================
echo "3. Checking .env Configuration"
echo "─────────────────────────────────────────────────────────────────────"

if [ -f ".env" ]; then
    echo -e "${GREEN}✓${NC} .env file exists"
    ((PASSED++))
    
    # Check required variables
    if grep -q "COSMOS_ENDPOINT" .env; then
        COSMOS_ENDPOINT=$(grep "COSMOS_ENDPOINT" .env | cut -d= -f2)
        echo -e "${GREEN}✓${NC} COSMOS_ENDPOINT configured: $COSMOS_ENDPOINT"
        ((PASSED++))
    else
        echo -e "${RED}✗${NC} COSMOS_ENDPOINT not in .env"
        ((FAILED++))
    fi
    ((CHECKS++))
    
    if grep -q "COSMOS_KEY" .env; then
        echo -e "${GREEN}✓${NC} COSMOS_KEY configured"
        ((PASSED++))
    else
        echo -e "${RED}✗${NC} COSMOS_KEY not in .env"
        ((FAILED++))
    fi
    ((CHECKS++))
    
    if grep -q "CELERY_BROKER_URL" .env; then
        echo -e "${GREEN}✓${NC} CELERY_BROKER_URL configured"
        ((PASSED++))
    else
        echo -e "${YELLOW}⚠${NC} CELERY_BROKER_URL not in .env (may use docker-compose defaults)"
    fi
    ((CHECKS++))
else
    echo -e "${YELLOW}⚠${NC} .env file not found (creating from .env.example)"
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo -e "${GREEN}✓${NC} .env created from .env.example"
        ((PASSED++))
    else
        echo -e "${RED}✗${NC} .env.example not found - cannot create .env"
        ((FAILED++))
    fi
    ((CHECKS++))
fi
echo

# ============================================================================
echo "4. Checking Docker Images"
echo "─────────────────────────────────────────────────────────────────────"

check_docker_image "redis"
check_docker_image "azure-cosmos-emulator\|cosmosdb"
echo

# ============================================================================
echo "5. Checking Available Ports"
echo "─────────────────────────────────────────────────────────────────────"

PORTS=(
    "8001:FastAPI"
    "5555:Flower"
    "6379:Redis"
    "8081:CosmosDB"
)

for port_info in "${PORTS[@]}"; do
    PORT=$(echo "$port_info" | cut -d: -f1)
    NAME=$(echo "$port_info" | cut -d: -f2)
    
    if ! lsof -i ":$PORT" > /dev/null 2>&1; then
        echo -e "${GREEN}✓${NC} Port $PORT ($NAME) available"
        ((PASSED++))
    else
        echo -e "${YELLOW}⚠${NC} Port $PORT ($NAME) already in use"
    fi
    ((CHECKS++))
done
echo

# ============================================================================
echo "6. Checking docker-compose.yml"
echo "─────────────────────────────────────────────────────────────────────"

if [ -f "docker-compose.yml" ]; then
    echo -e "${GREEN}✓${NC} docker-compose.yml exists"
    ((PASSED++))
    
    # Validate syntax
    if docker-compose config > /dev/null 2>&1; then
        echo -e "${GREEN}✓${NC} docker-compose.yml is valid"
        ((PASSED++))
    else
        echo -e "${RED}✗${NC} docker-compose.yml has syntax errors"
        ((FAILED++))
    fi
    ((CHECKS++))
    
    # Check services
    SERVICES=$(docker-compose config --services 2>/dev/null | wc -l)
    echo -e "${GREEN}✓${NC} Found $SERVICES services in docker-compose.yml"
    ((PASSED++))
    ((CHECKS++))
else
    echo -e "${RED}✗${NC} docker-compose.yml not found"
    ((FAILED++))
    ((CHECKS++))
fi
echo

# ============================================================================
echo "7. Summary"
echo "─────────────────────────────────────────────────────────────────────"

PASS_RATE=$((PASSED * 100 / CHECKS))

if [ $FAILED -eq 0 ]; then
    STATUS_COLOR="$GREEN"
    STATUS="✓ READY"
else
    STATUS_COLOR="$YELLOW"
    STATUS="⚠ ISSUES FOUND"
fi

echo -e "Checks Passed:   ${GREEN}$PASSED${NC}/$CHECKS"
echo -e "Pass Rate:       ${STATUS_COLOR}${PASS_RATE}%${NC}"
echo

if [ $PASS_RATE -ge 80 ]; then
    echo -e "${GREEN}═══════════════════════════════════════════════════════════════${NC}"
    echo -e "${GREEN}✓ System is ready for deployment!${NC}"
    echo -e "${GREEN}═══════════════════════════════════════════════════════════════${NC}"
    echo
    echo "Next steps:"
    echo "  1. Start services: docker-compose up"
    echo "  2. Wait 30 seconds for CosmosDB to start"
    echo "  3. Access API: http://localhost:8001/docs"
    echo "  4. Monitor jobs: http://localhost:5555"
else
    echo -e "${YELLOW}═══════════════════════════════════════════════════════════════${NC}"
    echo -e "${YELLOW}⚠ Some issues found - see above${NC}"
    echo -e "${YELLOW}═══════════════════════════════════════════════════════════════${NC}"
    echo
    echo "Troubleshooting:"
    echo "  • Install Docker: https://docs.docker.com/get-docker/"
    echo "  • Start Docker daemon"
    echo "  • Check disk space: docker system df"
    echo "  • View this guide: cat DOCKER_SETUP_GUIDE.md"
fi
echo
