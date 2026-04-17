# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AI-Driven Resale Price Intelligence System — a platform where sellers upload product images (mobile/laptop), the system evaluates condition and market trends via ML/AI, and suggests optimal resale pricing. Admins verify listings; buyers browse and purchase.

## Quick Start

```bash
# Single command to install deps, migrate DB, start all 3 services
./setup.sh

# Other commands
./setup.sh --stop    # Stop all services
./setup.sh --logs    # Tail logs
./setup.sh --clean   # Full rebuild (removes venvs, node_modules, DB)
```

**Requires**: Python 3.11+, Node.js 18+, npm.

## Architecture

Three local services, all started by `setup.sh`:

- **Frontend** (`:3000`): React 18 + Vite + Tailwind CSS
- **Backend** (`:8080`): Python FastAPI + DuckDB (embedded)
- **ML Service** (`:8000`): Python FastAPI + Claude AI / CNN image analysis

Each Python service has its own `.venv` virtualenv. Frontend uses Vite dev server with proxy to backend.

### Database: DuckDB (embedded)
- File at `./data/resale.duckdb`, no separate DB process
- Native Python `duckdb` package, no ORM
- SQL migrations in `backend/migrations/` applied on startup

### AI Provider Toggle
Configured in `.env` via `AI_PROVIDER`:
- `claude` — Uses Claude Opus 4.6 (Anthropic API or Vertex AI) for vision-based damage analysis
- `local` — Uses local CNN (ResNet18) fallback, works offline

### Design System: "The Predictive Atelier"
Dark theme from Stitch (project ID `5601986638499577916`). Neural Blue (#0b1326), Primary (#0052FF), Tertiary (#4edea3). Fonts: Lexend (headlines), Inter (body). Glassmorphism, no-border rule.

## Key Files

| File | Purpose |
|------|---------|
| `setup.sh` | Single entry point — installs, migrates, starts everything |
| `.env` / `.env.example` | Environment configuration |
| `backend/app/main.py` | Backend FastAPI app |
| `backend/app/database.py` | DuckDB connection + migration runner |
| `ml-service/app/main.py` | ML service FastAPI app |
| `ml-service/app/services/claude_analyzer.py` | Claude Vision wrapper |
| `ml-service/app/services/analyzer_factory.py` | AI provider toggle |
| `frontend/tailwind.config.js` | Atelier design tokens |

## Running Individual Services (development)

```bash
# Backend
cd backend && source .venv/bin/activate && uvicorn app.main:app --port 8080 --reload

# ML Service
cd ml-service && source .venv/bin/activate && uvicorn app.main:app --port 8000 --reload

# Frontend
cd frontend && npm run dev
```

## API Endpoints

- `POST /api/auth/register` — Register (SELLER/BUYER)
- `POST /api/auth/login` — Login, returns JWT
- `GET /api/products` — List approved products (public)
- `POST /api/products` — Upload product (Seller, multipart)
- `POST /api/pricing/{id}/analyze` — Trigger AI analysis (Seller)
- `PUT /api/products/{id}/status` — Approve/reject (Admin)

## User Roles

- **Seller**: upload products, view AI price suggestions, list products
- **Buyer**: browse marketplace, view product details and AI price insights
- **Admin**: approve/reject listings, monitor fraud, manage users
- Default admin: `admin@resale.ai` / `admin123`
