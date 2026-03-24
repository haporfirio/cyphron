#!/bin/bash
set -euo pipefail

# ============================================
# Cyphron — Deploy Script for VPS
# ============================================
# Usage: ssh into VPS, clone repo, run this script
#   git clone <repo-url> cyphron && cd cyphron
#   chmod +x deploy.sh && ./deploy.sh

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

info()  { echo -e "${GREEN}[INFO]${NC} $1"; }
warn()  { echo -e "${YELLOW}[WARN]${NC} $1"; }
error() { echo -e "${RED}[ERROR]${NC} $1"; exit 1; }

# -----------------------------------------------
# 1. Check/Install Docker and Docker Compose
# -----------------------------------------------
info "Checking Docker installation..."

if ! command -v docker &> /dev/null; then
    info "Installing Docker..."
    curl -fsSL https://get.docker.com | sh
    sudo systemctl enable docker
    sudo systemctl start docker
    sudo usermod -aG docker "$USER"
    warn "Docker installed. You may need to log out and back in for group changes."
else
    info "Docker already installed: $(docker --version)"
fi

if ! docker compose version &> /dev/null; then
    error "Docker Compose plugin not found. Install with: sudo apt install docker-compose-plugin"
fi
info "Docker Compose: $(docker compose version --short)"

# -----------------------------------------------
# 2. Setup environment file
# -----------------------------------------------
info "Setting up environment..."

if [ ! -f .env.production ]; then
    cp .env.production.example .env.production
    info "Created .env.production from template"

    # 3. Generate SECRET_KEY automatically
    SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))" 2>/dev/null || openssl rand -base64 32)
    sed -i "s|SECRET_KEY=.*|SECRET_KEY=${SECRET_KEY}|" .env.production

    # Generate POSTGRES_PASSWORD automatically
    PG_PASS=$(python3 -c "import secrets; print(secrets.token_urlsafe(24))" 2>/dev/null || openssl rand -base64 24)
    sed -i "s|POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=${PG_PASS}|" .env.production

    info "Generated SECRET_KEY and POSTGRES_PASSWORD"
    warn "Edit .env.production to set FRONTEND_URL, OPENROUTER_API_KEY, and other values"
    warn "  nano .env.production"
    echo ""
    read -p "Press Enter after editing .env.production (or Ctrl+C to abort)..."
else
    info ".env.production already exists, skipping creation"
fi

# Validate required vars
source .env.production
if [ -z "${POSTGRES_PASSWORD:-}" ] || [ "$POSTGRES_PASSWORD" = "CHANGE_ME_STRONG_PASSWORD" ]; then
    error "POSTGRES_PASSWORD not set in .env.production"
fi
if [ -z "${SECRET_KEY:-}" ] || echo "$SECRET_KEY" | grep -q "CHANGE_ME"; then
    error "SECRET_KEY not set in .env.production"
fi

# -----------------------------------------------
# 4. Build and start containers
# -----------------------------------------------
info "Building containers..."
docker compose -f docker-compose.prod.yml --env-file .env.production build

info "Starting containers..."
docker compose -f docker-compose.prod.yml --env-file .env.production up -d

# -----------------------------------------------
# 5. Wait for database to be ready
# -----------------------------------------------
info "Waiting for PostgreSQL to be ready..."
for i in $(seq 1 30); do
    if docker compose -f docker-compose.prod.yml exec -T postgres pg_isready -U cyphron &> /dev/null; then
        info "PostgreSQL is ready"
        break
    fi
    if [ "$i" -eq 30 ]; then
        error "PostgreSQL did not become ready in time"
    fi
    sleep 2
done

# -----------------------------------------------
# 6. Run database migrations
# -----------------------------------------------
info "Running database migrations..."
docker compose -f docker-compose.prod.yml exec -T backend alembic upgrade head

# -----------------------------------------------
# 7. Health check — verify all containers are running
# -----------------------------------------------
info "Verifying containers..."
echo ""

ALL_OK=true
for SERVICE in postgres redis backend celery-worker celery-beat nginx; do
    STATUS=$(docker compose -f docker-compose.prod.yml ps --format '{{.Status}}' "$SERVICE" 2>/dev/null | head -1)
    if echo "$STATUS" | grep -qi "up"; then
        echo -e "  ${GREEN}✓${NC} $SERVICE — $STATUS"
    else
        echo -e "  ${RED}✗${NC} $SERVICE — $STATUS"
        ALL_OK=false
    fi
done

echo ""

if [ "$ALL_OK" = false ]; then
    warn "Some services are not running. Check logs with:"
    echo "  docker compose -f docker-compose.prod.yml logs <service>"
    exit 1
fi

# -----------------------------------------------
# 8. Show access URLs
# -----------------------------------------------
FRONTEND_URL="${FRONTEND_URL:-http://$(curl -s ifconfig.me 2>/dev/null || echo 'YOUR_IP')}"

echo ""
info "========================================="
info "  Cyphron deployed successfully!"
info "========================================="
echo ""
echo -e "  Frontend:  ${GREEN}${FRONTEND_URL}${NC}"
echo -e "  API:       ${GREEN}${FRONTEND_URL}/api${NC}"
echo ""
echo "  Useful commands:"
echo "    docker compose -f docker-compose.prod.yml logs -f          # follow all logs"
echo "    docker compose -f docker-compose.prod.yml logs -f backend  # backend only"
echo "    docker compose -f docker-compose.prod.yml restart backend  # restart service"
echo "    docker compose -f docker-compose.prod.yml down             # stop all"
echo ""
echo "  HTTPS setup (after DNS is pointing to this server):"
echo "    sudo apt install certbot"
echo "    sudo certbot certonly --webroot -w /var/www/certbot -d your-domain.com"
echo "    # Copy certs to nginx-certs volume and uncomment HTTPS block in nginx/nginx.conf"
echo ""
