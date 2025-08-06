#!/bin/bash
# PDF Generation Service Deployment Script

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
COMPOSE_FILE="docker-compose.yml"
PROD_COMPOSE_FILE="docker-compose.prod.yml"
ENV_FILE=".env"

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_requirements() {
    log_info "Checking requirements..."
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed"
        exit 1
    fi
    
    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose is not installed"
        exit 1
    fi
    
    # Check environment file
    if [ ! -f "$ENV_FILE" ]; then
        log_warn "Environment file not found, copying from example"
        cp .env.example "$ENV_FILE"
        log_warn "Please edit $ENV_FILE with your configuration"
    fi
    
    log_info "Requirements check passed"
}

build_images() {
    log_info "Building Docker images..."
    docker-compose -f "$1" build --no-cache
    log_info "Images built successfully"
}

deploy_development() {
    log_info "Deploying development environment..."
    
    check_requirements
    build_images "$COMPOSE_FILE"
    
    # Start services
    docker-compose -f "$COMPOSE_FILE" up -d
    
    # Wait for services to be healthy
    log_info "Waiting for services to be ready..."
    sleep 10
    
    # Check service health
    docker-compose -f "$COMPOSE_FILE" ps
    
    log_info "Development deployment complete!"
    log_info "API available at: http://localhost:5000"
    log_info "Flower monitoring at: http://localhost:5555 (with --profile monitoring)"
}

deploy_production() {
    log_info "Deploying production environment..."
    
    check_requirements
    build_images "$PROD_COMPOSE_FILE"
    
    # Start services
    docker-compose -f "$PROD_COMPOSE_FILE" up -d
    
    # Wait for services to be healthy
    log_info "Waiting for services to be ready..."
    sleep 15
    
    # Check service health
    docker-compose -f "$PROD_COMPOSE_FILE" ps
    
    log_info "Production deployment complete!"
    log_info "API available at: http://localhost (behind nginx)"
}

scale_workers() {
    local count=$1
    local compose_file=$2
    
    log_info "Scaling PDF workers to $count instances..."
    docker-compose -f "$compose_file" up --scale celery-worker=$count -d
    log_info "Workers scaled successfully"
}

stop_services() {
    local compose_file=$1
    log_info "Stopping services..."
    docker-compose -f "$compose_file" down
    log_info "Services stopped"
}

cleanup() {
    local compose_file=$1
    log_info "Cleaning up..."
    docker-compose -f "$compose_file" down -v --remove-orphans
    docker system prune -f
    log_info "Cleanup complete"
}

show_logs() {
    local service=$1
    local compose_file=$2
    docker-compose -f "$compose_file" logs -f "$service"
}

show_status() {
    local compose_file=$1
    log_info "Service Status:"
    docker-compose -f "$compose_file" ps
    
    log_info "Resource Usage:"
    docker stats --no-stream
}

# Main script
case "$1" in
    "dev")
        deploy_development
        ;;
    "prod")
        deploy_production
        ;;
    "scale")
        if [ -z "$2" ] || [ -z "$3" ]; then
            log_error "Usage: $0 scale <worker_count> <dev|prod>"
            exit 1
        fi
        compose_file="$COMPOSE_FILE"
        if [ "$3" = "prod" ]; then
            compose_file="$PROD_COMPOSE_FILE"
        fi
        scale_workers "$2" "$compose_file"
        ;;
    "stop")
        compose_file="$COMPOSE_FILE"
        if [ "$2" = "prod" ]; then
            compose_file="$PROD_COMPOSE_FILE"
        fi
        stop_services "$compose_file"
        ;;
    "cleanup")
        compose_file="$COMPOSE_FILE"
        if [ "$2" = "prod" ]; then
            compose_file="$PROD_COMPOSE_FILE"
        fi
        cleanup "$compose_file"
        ;;
    "logs")
        if [ -z "$2" ]; then
            log_error "Usage: $0 logs <service_name> [dev|prod]"
            exit 1
        fi
        compose_file="$COMPOSE_FILE"
        if [ "$3" = "prod" ]; then
            compose_file="$PROD_COMPOSE_FILE"
        fi
        show_logs "$2" "$compose_file"
        ;;
    "status")
        compose_file="$COMPOSE_FILE"
        if [ "$2" = "prod" ]; then
            compose_file="$PROD_COMPOSE_FILE"
        fi
        show_status "$compose_file"
        ;;
    *)
        echo "PDF Generation Service Deployment Script"
        echo ""
        echo "Usage: $0 <command> [options]"
        echo ""
        echo "Commands:"
        echo "  dev                    Deploy development environment"
        echo "  prod                   Deploy production environment"
        echo "  scale <count> <env>    Scale workers (env: dev|prod)"
        echo "  stop [env]             Stop services (env: dev|prod)"
        echo "  cleanup [env]          Stop and cleanup (env: dev|prod)"
        echo "  logs <service> [env]   Show service logs (env: dev|prod)"
        echo "  status [env]           Show service status (env: dev|prod)"
        echo ""
        echo "Examples:"
        echo "  $0 dev                 # Deploy development"
        echo "  $0 prod                # Deploy production"
        echo "  $0 scale 5 dev         # Scale to 5 workers in dev"
        echo "  $0 logs celery-worker  # Show worker logs"
        echo "  $0 status prod         # Show production status"
        ;;
esac
