#!/usr/bin/env bash
# ================================================================
# AI Resale Intelligence System — setup.sh
# Spring Boot Microservices + Python ML Service + React Frontend
# ================================================================
# IMPORTANT: Never use "set -u" — on macOS bash 3.x, iterating
# "$@" with zero arguments triggers "@: unbound variable".
# We use "set -e" only and guard every variable explicitly.
set -e

# ================================================================
# COLOURS
# ================================================================
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'
BOLD='\033[1m'

# ================================================================
# PATHS
# ================================================================
PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
PIDS_FILE="$PROJECT_DIR/.service_pids"
LOG_DIR="$PROJECT_DIR/logs"
BACKEND_DIR="$PROJECT_DIR/backend"
ML_DIR="$PROJECT_DIR/ml-service"
FRONTEND_DIR="$PROJECT_DIR/frontend"

CNN_WEIGHTS="$ML_DIR/app/weights/cnn_damage.pt"
GNN_WEIGHTS="$ML_DIR/app/weights/gnn_market.pt"

# ================================================================
# LOGGING HELPERS
# ================================================================
log_info()    { echo -e "${CYAN}[INFO]${NC}  $1"; }
log_ok()      { echo -e "${GREEN}[OK]${NC}    $1"; }
log_warn()    { echo -e "${YELLOW}[WARN]${NC}  $1"; }
log_error()   { echo -e "${RED}[ERROR]${NC} $1"; }
log_step()    { echo -e "\n${BLUE}${BOLD}▶  $1${NC}"; }

# ================================================================
# BANNER
# ================================================================
print_banner() {
    echo ""
    echo -e "${BLUE}${BOLD}"
    echo "  ╔══════════════════════════════════════════════════════╗"
    echo "  ║   AI Resale Intelligence System                      ║"
    echo "  ║   Spring Boot Microservices + ML Intelligence        ║"
    echo "  ╚══════════════════════════════════════════════════════╝"
    echo -e "${NC}"
}

# ================================================================
# ARGUMENT PARSING
# Safe — guarded with $# check to avoid @: unbound variable
# on macOS bash 3.x when no arguments are passed.
# ================================================================
ACTION="start"
FORCE_RETRAIN="false"
FORCE_BUILD="false"

if [ "$#" -gt 0 ]; then
    for arg in "$@"; do
        case "$arg" in
            --stop)    ACTION="stop"  ;;
            --logs)    ACTION="logs"  ;;
            --clean)   ACTION="clean" ;;
            --help)    ACTION="help"  ;;
            --retrain) FORCE_RETRAIN="true" ;;
            --build)   FORCE_BUILD="true"   ;;
            *)
                log_warn "Unknown flag: $arg — ignored"
                ;;
        esac
    done
fi

# ================================================================
# HELP
# ================================================================
if [ "$ACTION" = "help" ]; then
    echo ""
    echo "Usage: ./setup.sh [FLAGS]"
    echo ""
    echo "  (none)      Install deps → skip retrain if models exist → start all services"
    echo "  --build     Force rebuild Spring Boot JARs, then start all services"
    echo "  --retrain   Force retrain ML models even if weights already exist"
    echo "  --stop      Stop all running services (ML, Spring Boot, Frontend)"
    echo "  --clean     Full clean: stop services, remove venvs / node_modules / JARs"
    echo "  --logs      Tail all service log files"
    echo "  --help      Show this message"
    echo ""
    echo "Examples:"
    echo "  ./setup.sh              # Normal run"
    echo "  ./setup.sh --build      # Rebuild JARs and restart everything"
    echo "  ./setup.sh --retrain    # Force retrain ML models"
    echo "  ./setup.sh --stop       # Kill all services"
    echo "  ./setup.sh --clean      # Wipe everything and start fresh"
    echo ""
    exit 0
fi

# ================================================================
# STOP — kill all tracked services
# ================================================================
do_stop() {
    log_info "Stopping all services..."

    if [ -f "$PIDS_FILE" ]; then
        while IFS= read -r pid; do
            if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
                kill "$pid" 2>/dev/null || true
                log_ok "Stopped PID $pid"
            fi
        done < "$PIDS_FILE"
        rm -f "$PIDS_FILE"
    fi

    # Belt-and-suspenders: kill by process name
    pkill -f "uvicorn app.main:app"     2>/dev/null || true
    pkill -f "api-gateway.*\.jar"       2>/dev/null || true
    pkill -f "auth-service.*\.jar"      2>/dev/null || true
    pkill -f "product-service.*\.jar"   2>/dev/null || true
    pkill -f "pricing-service.*\.jar"   2>/dev/null || true
    pkill -f "admin-service.*\.jar"     2>/dev/null || true
    pkill -f "vite"                     2>/dev/null || true

    # Give processes time to die
    sleep 1
    log_ok "All services stopped."
}

if [ "$ACTION" = "stop" ]; then
    do_stop
    exit 0
fi

# ================================================================
# CLEAN
# ================================================================
if [ "$ACTION" = "clean" ]; then
    do_stop
    log_warn "Cleaning all build artefacts..."

    # Remove ML venv — use || true to handle permission errors gracefully
    if [ -d "$ML_DIR/.venv" ]; then
        rm -rf "$ML_DIR/.venv" 2>/dev/null || {
            log_warn "Could not remove ml-service/.venv (permission denied) — skipping"
        }
        log_ok "Removed ml-service/.venv"
    fi

    if [ -d "$FRONTEND_DIR/node_modules" ]; then
        rm -rf "$FRONTEND_DIR/node_modules" 2>/dev/null || true
        log_ok "Removed frontend/node_modules"
    fi

    for svc in api-gateway auth-service product-service pricing-service admin-service; do
        if [ -d "$BACKEND_DIR/$svc/target" ]; then
            rm -rf "$BACKEND_DIR/$svc/target" 2>/dev/null || true
            log_ok "Removed backend/$svc/target"
        fi
    done

    rm -f "$PIDS_FILE" 2>/dev/null || true
    rm -f "$LOG_DIR"/*.log 2>/dev/null || true

    log_ok "Clean complete. Run ./setup.sh to rebuild."
    exit 0
fi

# ================================================================
# LOGS
# ================================================================
if [ "$ACTION" = "logs" ]; then
    if ls "$LOG_DIR"/*.log >/dev/null 2>&1; then
        log_info "Tailing all logs — Ctrl+C to exit..."
        tail -f "$LOG_DIR"/*.log
    else
        log_warn "No log files found. Run ./setup.sh first."
    fi
    exit 0
fi

# ================================================================
# ===========================  MAIN  ============================
# ================================================================
print_banner

mkdir -p "$LOG_DIR"
mkdir -p "$PROJECT_DIR/data/uploads"

# ────────────────────────────────────────────────────────────────
# If --build is passed: stop existing services first so ports
# are free, then rebuild, then start fresh.
# ────────────────────────────────────────────────────────────────
if [ "$FORCE_BUILD" = "true" ]; then
    log_info "--build flag: stopping any running services first..."
    do_stop
fi

# ================================================================
# STEP 1 — Prerequisites
# ================================================================
log_step "Checking prerequisites"

require_cmd() {
    local cmd="$1"
    local hint="$2"
    if ! command -v "$cmd" >/dev/null 2>&1; then
        log_error "Required command not found: $cmd"
        log_error "Install hint: $hint"
        exit 1
    fi
}

require_cmd python3 "https://www.python.org/downloads/"
require_cmd node    "https://nodejs.org/"
require_cmd npm     "https://nodejs.org/"
require_cmd java    "https://adoptium.net/ (Java 17+)"

# Add Homebrew bin to PATH so mvn can be found on macOS
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
require_cmd mvn     "brew install maven  OR  https://maven.apache.org/"

log_ok "python3  — $(python3 --version 2>&1)"
log_ok "node     — $(node --version)"
log_ok "npm      — $(npm --version)"
log_ok "java     — $(java -version 2>&1 | head -1)"
log_ok "mvn      — $(mvn --version 2>&1 | head -1)"

# ================================================================
# STEP 2 — .env file
# ================================================================
log_step "Environment configuration"

if [ ! -f "$PROJECT_DIR/.env" ]; then
    if [ -f "$PROJECT_DIR/.env.example" ]; then
        cp "$PROJECT_DIR/.env.example" "$PROJECT_DIR/.env"
        log_info "Created .env from .env.example"
    else
        cat > "$PROJECT_DIR/.env" <<'ENVEOF'
DB_URL=jdbc:postgresql://localhost:5432/resale_db
DB_USER=resale_user
DB_PASS=resale_pass
JWT_SECRET=resale-intelligence-jwt-secret-key-2024-production-grade
ML_SERVICE_URL=http://localhost:8000
AI_PROVIDER=local
CLAUDE_API_KEY=
UPLOAD_PATH=./data/uploads
ENVEOF
        log_info "Created minimal .env"
    fi
else
    log_ok ".env already exists"
fi

# Source the .env so env vars are available to child processes (Java JARs, uvicorn)
# This lets Spring Boot read DB_URL, JWT_SECRET, etc. from the environment.
if [ -f "$PROJECT_DIR/.env" ]; then
    set -a   # auto-export all variables
    # shellcheck disable=SC1090
    . "$PROJECT_DIR/.env" 2>/dev/null || true
    set +a
    log_ok ".env loaded"
fi

# ================================================================
# STEP 3 — Port availability
# ================================================================
log_step "Checking port availability"

check_port() {
    local port="$1"
    local label="$2"
    if lsof -Pi :"$port" -sTCP:LISTEN -t >/dev/null 2>&1; then
        log_error "Port $port ($label) is already in use."
        log_error "  Kill it:  lsof -i :$port | grep LISTEN"
        log_error "  Or run:   ./setup.sh --stop"
        exit 1
    fi
}

check_port 8000 "ML Service"
check_port 8080 "API Gateway"
check_port 8081 "Auth Service"
check_port 8082 "Product Service"
check_port 8083 "Pricing Service"
check_port 8084 "Admin Service"
check_port 3000 "Frontend"

log_ok "All ports available: 8000, 8080–8084, 3000"

# ================================================================
# STEP 4 — PostgreSQL
# ================================================================
log_step "PostgreSQL check"

pg_is_up() {
    # Try pg_isready first, then fall back to nc (netcat) for portability
    if command -v pg_isready >/dev/null 2>&1; then
        pg_isready -h localhost -p 5432 -q 2>/dev/null
    else
        nc -z localhost 5432 2>/dev/null
    fi
}

if pg_is_up; then
    log_ok "PostgreSQL is running on localhost:5432"

    if command -v psql >/dev/null 2>&1; then
        # Create DB if missing
        psql -U postgres -tc \
            "SELECT 1 FROM pg_database WHERE datname='resale_db'" \
            2>/dev/null | grep -q 1 \
            || psql -U postgres -c "CREATE DATABASE resale_db;" 2>/dev/null || true

        # Create user if missing
        psql -U postgres -tc \
            "SELECT 1 FROM pg_roles WHERE rolname='resale_user'" \
            2>/dev/null | grep -q 1 \
            || psql -U postgres -c \
               "CREATE USER resale_user WITH PASSWORD 'resale_pass';" \
               2>/dev/null || true

        # Grant
        psql -U postgres \
            -c "GRANT ALL PRIVILEGES ON DATABASE resale_db TO resale_user;" \
            2>/dev/null || true

        log_ok "Database 'resale_db' is provisioned"
    fi
else
    # ── Try to start via Docker automatically ─────────────────────
    if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
        log_info "PostgreSQL not found — starting via Docker..."

        # If container already exists (stopped), just start it
        if docker ps -a --format '{{.Names}}' 2>/dev/null | grep -q "^resale-pg$"; then
            docker start resale-pg >/dev/null 2>&1 || true
            log_info "Restarted existing 'resale-pg' Docker container"
        else
            docker run -d \
                --name resale-pg \
                -e POSTGRES_DB=resale_db \
                -e POSTGRES_USER=resale_user \
                -e POSTGRES_PASSWORD=resale_pass \
                -p 5432:5432 \
                postgres:15 >/dev/null 2>&1
            log_info "Started new 'resale-pg' Docker container"
        fi

        # Wait up to 30s for PostgreSQL to accept connections
        log_info "Waiting for PostgreSQL to be ready..."
        pg_wait=0
        until pg_is_up || [ "$pg_wait" -ge 30 ]; do
            sleep 2
            pg_wait=$((pg_wait + 2))
        done

        if pg_is_up; then
            log_ok "PostgreSQL is up via Docker on localhost:5432"
        else
            log_error "PostgreSQL container started but is not accepting connections."
            log_error "Check logs:  docker logs resale-pg"
            exit 1
        fi
    else
        log_error "PostgreSQL is not running and Docker is not available."
        log_error ""
        log_error "  Option 1 — Install Docker Desktop and re-run ./setup.sh"
        log_error "  Option 2 — Start PostgreSQL manually:"
        log_error "    docker run -d --name resale-pg \\"
        log_error "      -e POSTGRES_DB=resale_db \\"
        log_error "      -e POSTGRES_USER=resale_user \\"
        log_error "      -e POSTGRES_PASSWORD=resale_pass \\"
        log_error "      -p 5432:5432 postgres:15"
        log_error "  Option 3 — Install PostgreSQL locally and create the database."
        exit 1
    fi
fi

# ================================================================
# STEP 5 — ML Service: Python venv + packages
# ================================================================
log_step "ML Service — Python environment"

if [ ! -d "$ML_DIR/.venv" ]; then
    python3 -m venv "$ML_DIR/.venv"
    log_info "Created virtual environment"
fi

PY="$ML_DIR/.venv/bin/python"
PIP="$ML_DIR/.venv/bin/pip"

# Upgrade pip quietly
"$PIP" install --upgrade pip --quiet 2>/dev/null || true

PY_VER=$("$PY" --version 2>&1)
log_info "Installing dependencies for $PY_VER ..."

# Save pip output to log; show it only on failure
if ! "$PIP" install -r "$ML_DIR/requirements.txt" \
        --upgrade --quiet \
        >"$LOG_DIR/pip-ml.log" 2>&1; then
    log_error "pip install FAILED. Full output:"
    cat "$LOG_DIR/pip-ml.log"
    log_error "Python 3.13 needs torch>=2.6.0 — check ml-service/requirements.txt"
    exit 1
fi

log_ok "ML service dependencies installed"

# ================================================================
# STEP 6 — Training data (first run only)
# ================================================================
log_step "ML Training data"

CNN_DATA_DIR="$PROJECT_DIR/data/training/cnn/images/EXCELLENT"
GNN_DATA_FILE="$PROJECT_DIR/data/training/gnn/market_prices.csv"

if [ ! -d "$CNN_DATA_DIR" ] || [ ! -f "$GNN_DATA_FILE" ]; then
    log_info "Collecting training data — first run only..."
    cd "$PROJECT_DIR"
    "$PY" scripts/collect_all.py 2>&1 \
        | grep -E "(INFO|Total|Complete|Error)" || true
    log_ok "Training data collected"
else
    log_ok "Training data already present — skipping"
fi
cd "$PROJECT_DIR"

# ================================================================
# STEP 7 — ML Model weights (smart cache + --retrain)
# ================================================================
log_step "ML Model weights"

if [ "$FORCE_RETRAIN" = "true" ]; then
    log_warn "--retrain: deleting existing weights..."
    rm -f "$CNN_WEIGHTS" "$GNN_WEIGHTS"
fi

if [ -f "$CNN_WEIGHTS" ] && [ -f "$GNN_WEIGHTS" ]; then
    log_ok "Models already exist — skipping training"
    log_info "  CNN : $(du -sh "$CNN_WEIGHTS" 2>/dev/null | cut -f1)"
    log_info "  GNN : $(du -sh "$GNN_WEIGHTS" 2>/dev/null | cut -f1)"
    log_info "  Use --retrain to force retraining"
else
    mkdir -p "$ML_DIR/app/weights"
    cd "$ML_DIR"

    if [ ! -f "$CNN_WEIGHTS" ]; then
        log_info "Training CNN damage detection model..."
        "$PY" -m app.models.train_cnn 2>&1 \
            | grep -E "(Epoch|accuracy|saved|WARNING)" || true
        if [ -f "$CNN_WEIGHTS" ]; then
            log_ok "CNN model saved"
        else
            log_warn "CNN weights not found after training — check logs"
        fi
    else
        log_ok "CNN weights already exist"
    fi

    if [ ! -f "$GNN_WEIGHTS" ]; then
        log_info "Training GNN market intelligence model..."
        "$PY" -m app.models.train_gnn 2>&1 \
            | grep -E "(Epoch|accuracy|saved|WARNING)" || true
        if [ -f "$GNN_WEIGHTS" ]; then
            log_ok "GNN model saved"
        else
            log_warn "GNN weights not found after training — check logs"
        fi
    else
        log_ok "GNN weights already exist"
    fi

    cd "$PROJECT_DIR"
fi

# ================================================================
# STEP 8 — Spring Boot: build JARs
# ================================================================
log_step "Spring Boot — build"

# Check whether any JAR is missing
needs_build="$FORCE_BUILD"
if [ "$needs_build" = "false" ]; then
    for svc in api-gateway auth-service product-service pricing-service admin-service; do
        jar="$BACKEND_DIR/$svc/target/$svc-1.0.0.jar"
        if [ ! -f "$jar" ]; then
            needs_build="true"
            log_info "Missing JAR: $svc — will build"
        fi
    done
fi

if [ "$needs_build" = "true" ]; then
    log_info "Running Maven build (first build downloads ~200 MB deps)..."
    cd "$BACKEND_DIR"

    #
    # -U  : force-update snapshots/releases so Maven fetches Lombok 1.18.34
    #       and does NOT use a stale 1.18.30 from the local cache.
    # Full output is written to the log file; INFO lines are filtered to
    # keep the terminal readable while still showing all ERRORs.
    #
    mvn clean package -DskipTests -U --no-transfer-progress \
        2>&1 | tee "$LOG_DIR/maven-build.log" \
             | grep -E "^\[ERROR\]|^\[WARNING\]|BUILD|Epoch|---" || true

    cd "$PROJECT_DIR"

    # Verify JARs were produced; show any ERROR lines from the log on failure
    all_ok="true"
    for svc in api-gateway auth-service product-service pricing-service admin-service; do
        jar="$BACKEND_DIR/$svc/target/$svc-1.0.0.jar"
        if [ -f "$jar" ]; then
            sz=$(du -sh "$jar" 2>/dev/null | cut -f1)
            log_ok "JAR ready: $svc ($sz)"
        else
            log_error "JAR NOT produced: $jar"
            all_ok="false"
        fi
    done

    if [ "$all_ok" = "false" ]; then
        echo ""
        log_error "Build failed. Relevant errors from maven-build.log:"
        grep "^\[ERROR\]" "$LOG_DIR/maven-build.log" | head -40 || true
        echo ""
        log_error "Full log: $LOG_DIR/maven-build.log"
        exit 1
    fi
    log_ok "All Spring Boot JARs built"
else
    log_ok "All Spring Boot JARs exist (pass --build to rebuild)"
fi

# ================================================================
# STEP 9 — Frontend dependencies
# ================================================================
log_step "Frontend — npm install"

cd "$FRONTEND_DIR"
if [ ! -d "node_modules" ]; then
    npm install --silent
fi
cd "$PROJECT_DIR"
log_ok "Frontend dependencies ready"

# ================================================================
# STEP 10 — START ALL SERVICES
# ================================================================
log_step "Starting services"

rm -f "$PIDS_FILE"
touch "$PIDS_FILE"

# ── helper: wait until an HTTP endpoint returns 200 ─────────────
wait_http() {
    local url="$1"
    local label="$2"
    local max="${3:-45}"
    local n=0

    log_info "Waiting for $label at $url ..."
    while ! curl -sf "$url" >/dev/null 2>&1; do
        n=$((n + 1))
        if [ "$n" -gt "$max" ]; then
            log_error "$label did not respond after $((max * 2)) seconds"
            return 1
        fi
        sleep 2
    done
    return 0
}

# ── helper: start a Spring Boot JAR ─────────────────────────────
start_jar() {
    local name="$1"
    local port="$2"
    local jar="$BACKEND_DIR/$name/target/$name-1.0.0.jar"
    local log="$LOG_DIR/$name.log"

    log_info "Starting $name on :$port ..."
    java -jar "$jar" --server.port="$port" > "$log" 2>&1 &
    local pid=$!
    echo "$pid" >> "$PIDS_FILE"

    if wait_http "http://localhost:$port/actuator/health" "$name" 45; then
        log_ok "$name is UP  →  http://localhost:$port"
    else
        log_error "$name failed. Last 25 log lines:"
        tail -25 "$log"
        exit 1
    fi
}

# ── 1. ML Service ────────────────────────────────────────────────
log_info "Starting ML service on :8000 ..."
cd "$ML_DIR"
"$ML_DIR/.venv/bin/uvicorn" app.main:app \
    --host 0.0.0.0 --port 8000 \
    > "$LOG_DIR/ml-service.log" 2>&1 &
ML_PID=$!
echo "$ML_PID" >> "$PIDS_FILE"
cd "$PROJECT_DIR"

if wait_http "http://localhost:8000/health" "ML service" 45; then
    log_ok "ML service is UP  →  http://localhost:8000"
else
    log_error "ML service failed. Last 25 log lines:"
    tail -25 "$LOG_DIR/ml-service.log"
    exit 1
fi

# ── 2. Auth Service ──────────────────────────────────────────────
start_jar "auth-service" 8081

# ── 3. Product Service ───────────────────────────────────────────
start_jar "product-service" 8082

# ── 4. Pricing Service ───────────────────────────────────────────
start_jar "pricing-service" 8083

# ── 5. Admin Service ─────────────────────────────────────────────
start_jar "admin-service" 8084

# ── 6. API Gateway ───────────────────────────────────────────────
# Started last so all upstreams are already alive
start_jar "api-gateway" 8080

# ── 7. Frontend (React + Vite) ───────────────────────────────────
log_info "Starting frontend on :3000 ..."
cd "$FRONTEND_DIR"
npm run dev -- --host 0.0.0.0 --port 3000 \
    > "$LOG_DIR/frontend.log" 2>&1 &
FE_PID=$!
echo "$FE_PID" >> "$PIDS_FILE"
cd "$PROJECT_DIR"

if wait_http "http://localhost:3000" "Frontend" 25; then
    log_ok "Frontend is UP  →  http://localhost:3000"
else
    log_error "Frontend failed. Last 15 log lines:"
    tail -15 "$LOG_DIR/frontend.log"
    exit 1
fi

# ================================================================
# DONE
# ================================================================
echo ""
echo -e "${GREEN}${BOLD}╔══════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}${BOLD}║  ✅  All services are running!                       ║${NC}"
echo -e "${GREEN}${BOLD}╚══════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "  ${CYAN}${BOLD}Public endpoints${NC}"
echo -e "  ├─ Frontend      →  http://localhost:3000"
echo -e "  ├─ API Gateway   →  http://localhost:8080"
echo -e "  └─ ML API docs   →  http://localhost:8000/docs"
echo ""
echo -e "  ${CYAN}${BOLD}Internal services${NC}"
echo -e "  ├─ Auth          →  http://localhost:8081/api/auth/health"
echo -e "  ├─ Products      →  http://localhost:8082/api/products/health"
echo -e "  ├─ Pricing       →  http://localhost:8083/api/pricing/health"
echo -e "  └─ Admin         →  http://localhost:8084/api/admin/health"
echo ""
echo -e "  ${YELLOW}${BOLD}Default admin${NC}  admin@resale.ai / admin123"
echo ""
echo -e "  ${BOLD}Commands${NC}"
echo -e "  ├─ ./setup.sh --logs      tail all logs"
echo -e "  ├─ ./setup.sh --stop      stop everything"
echo -e "  ├─ ./setup.sh --build     rebuild JARs + restart"
echo -e "  ├─ ./setup.sh --retrain   force ML retraining"
echo -e "  └─ ./setup.sh --clean     full wipe + rebuild"
echo ""
echo -e "  ${BOLD}Logs${NC}  →  $LOG_DIR/"
echo ""
