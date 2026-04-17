# AI-Driven Resale Price Intelligence System — Architecture & Development Plan

## Context

This is a final year project for a university student. The system must:
- Run entirely on macOS (Apple Silicon) via a **single shell script** (`setup.sh`)
- Use **Docker Compose** so the cousin can clone from GitHub and run one command
- Use **DuckDB** (embedded, no separate DB server) instead of PostgreSQL
- Match the existing **Stitch UI/UX designs** ("The Predictive Atelier" — dark theme, Neural Blue, glassmorphism)
- Be a fully functional AI-powered resale marketplace with CNN image analysis + price prediction

## Existing Stitch UI Screens (Project ID: 5601986638499577916)

| Screen | Purpose |
|--------|---------|
| Landing Page - AI Hero | Public homepage with hero section, features showcase |
| Login - Predictive Atelier | User login/registration (dark theme) |
| Marketplace - AI Insights | Product browsing with AI price insights for buyers |
| Seller Dashboard & AI Scan | Seller uploads, AI scan results, price suggestions |
| Admin Verification Portal | Admin reviews/approves product listings |
| Admin Login - Secure Portal | Separate admin authentication |
| + Theme Support variants | Light/dark theme toggle versions of above |

## Design System: "The Predictive Atelier"

- **Colors**: Neural Blue base (`#0b1326`), Primary accent (`#0052FF` / `#b7c4ff`), Success Emerald (`#4edea3`)
- **Fonts**: Lexend (headlines), Inter (body)
- **Style**: Glassmorphism, no-border rule (use tonal surface shifts), ambient luminosity (no drop shadows), `12-16px` border radius
- **Components**: No 1px dividers, no sharp corners, no pure black/white

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────┐
│                   Docker Compose                     │
│                                                     │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────┐ │
│  │  Frontend    │  │   Backend    │  │ ML Service  │ │
│  │  React.js    │  │ Spring Boot  │  │  FastAPI    │ │
│  │  Tailwind    │  │  Java 21     │  │  Python 3.11│ │
│  │  Port: 3000  │  │  Port: 8080  │  │  Port: 8000 │ │
│  │             │  │             │  │             │ │
│  │  Axios ──────┼──▶ REST API   │  │  CNN Model  │ │
│  │             │  │  Spring JDBC─┼──▶ /analyze   │ │
│  │             │  │  JWT Auth    │  │  /predict   │ │
│  │             │  │             │  │             │ │
│  └─────────────┘  │  ┌────────┐ │  └────────────┘ │
│                   │  │DuckDB  │ │                   │
│                   │  │(embed) │ │                   │
│                   │  └────────┘ │                   │
│                   └──────────────┘                   │
│                                                     │
│  Shared: ./data/ volume (DuckDB file + uploads)     │
└─────────────────────────────────────────────────────┘
```

### Key Architecture Decisions

1. **DuckDB (embedded)** — lives inside the Spring Boot backend. Single-writer model is fine since only the backend writes. ML service communicates via REST API (no direct DB access). DuckDB file stored on a Docker volume at `./data/resale.duckdb`.

2. **Spring JDBC Template** (not Hibernate/JPA) — DuckDB lacks a proper Hibernate dialect. Spring JdbcTemplate works perfectly with DuckDB's JDBC driver (`org.duckdb:duckdb_jdbc`). SQL migrations managed via Flyway with raw SQL scripts.

3. **ML Service is stateless** — receives product data + images via REST API from backend, runs CNN inference, returns damage score + price prediction. No direct DB dependency.

4. **Docker images use native ARM64** — `eclipse-temurin:21-jdk-alpine` (Java), `python:3.11-slim` (ML), `node:20-alpine` (React). All have native Apple Silicon support. PyTorch CPU-only for inference.

5. **Image storage** — uploaded product images stored on shared Docker volume `./data/uploads/`. Backend serves them and forwards to ML service for analysis.

---

## Project Structure

```
Danny-project/
├── setup.sh                          # Single entry point
├── docker-compose.yml                # All 3 services
├── .env.example                      # Template environment variables
├── CLAUDE.md
├── doc.txt
│
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── tailwind.config.js            # Predictive Atelier theme tokens
│   ├── public/
│   └── src/
│       ├── App.jsx
│       ├── main.jsx
│       ├── theme/                    # Design system constants
│       │   └── colors.js
│       ├── components/               # Reusable UI components
│       │   ├── Navbar.jsx
│       │   ├── GlassCard.jsx
│       │   ├── PrimaryButton.jsx
│       │   └── AIInsightBadge.jsx
│       ├── pages/
│       │   ├── Landing.jsx
│       │   ├── Login.jsx
│       │   ├── Register.jsx
│       │   ├── Marketplace.jsx
│       │   ├── ProductDetail.jsx
│       │   ├── SellerDashboard.jsx
│       │   ├── SellerUpload.jsx
│       │   ├── AdminLogin.jsx
│       │   ├── AdminPortal.jsx
│       │   └── NotFound.jsx
│       ├── hooks/                    # Custom hooks
│       │   └── useAuth.js
│       ├── context/
│       │   └── AuthContext.jsx
│       └── api/
│           └── client.js             # Axios instance + interceptors
│
├── backend/
│   ├── Dockerfile
│   ├── pom.xml                       # Maven (Java 21, Spring Boot 3.x)
│   └── src/main/
│       ├── java/com/resale/
│       │   ├── ResaleApplication.java
│       │   ├── config/
│       │   │   ├── SecurityConfig.java       # JWT + CORS
│       │   │   ├── DuckDBConfig.java         # DataSource setup
│       │   │   └── WebConfig.java
│       │   ├── auth/
│       │   │   ├── AuthController.java
│       │   │   ├── AuthService.java
│       │   │   ├── JwtUtil.java
│       │   │   └── JwtFilter.java
│       │   ├── product/
│       │   │   ├── ProductController.java
│       │   │   ├── ProductService.java
│       │   │   ├── ProductRepository.java    # JdbcTemplate-based
│       │   │   └── Product.java              # POJO (not JPA entity)
│       │   ├── pricing/
│       │   │   ├── PricingController.java
│       │   │   ├── PricingService.java       # Calls ML service
│       │   │   └── PriceResult.java
│       │   ├── admin/
│       │   │   ├── AdminController.java
│       │   │   └── AdminService.java
│       │   └── user/
│       │       ├── UserRepository.java
│       │       └── User.java
│       └── resources/
│           ├── application.yml
│           └── db/migration/                 # Flyway SQL migrations
│               ├── V1__create_users.sql
│               ├── V2__create_products.sql
│               ├── V3__create_price_predictions.sql
│               └── V4__seed_data.sql
│
├── ml-service/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py                   # FastAPI app
│       ├── routers/
│       │   ├── image_analysis.py     # POST /analyze — CNN or Claude
│       │   └── price_prediction.py   # POST /predict — price model
│       ├── models/
│       │   ├── cnn_model.py          # CNN architecture (local fallback)
│       │   └── price_model.py        # Price prediction model
│       ├── services/
│       │   ├── claude_analyzer.py    # Claude Vision wrapper (Anthropic + Vertex)
│       │   ├── image_processor.py    # OpenCV preprocessing
│       │   ├── analyzer_factory.py   # Toggle: Claude vs Local CNN
│       │   └── predictor.py          # Inference orchestrator
│       └── weights/                  # Pre-trained model weights (local mode)
│           └── .gitkeep
│
└── data/                             # Docker volume mount
    ├── .gitkeep
    └── uploads/
        └── .gitkeep
```

---

## Technology Stack (Final)

| Layer | Technology | Notes |
|-------|-----------|-------|
| Frontend | React 18 + Vite + Tailwind CSS | Matching Stitch dark theme |
| Backend | Spring Boot 3.3+ / Java 21 | REST API, JWT auth |
| DB Access | Spring JdbcTemplate + Flyway | Raw SQL, no Hibernate |
| Database | DuckDB (embedded via JDBC) | File: `./data/resale.duckdb` |
| ML Service | Python 3.11 + FastAPI | CNN + Claude AI + price prediction |
| ML Framework | PyTorch (CPU) + OpenCV | Fallback image analysis |
| AI Provider | Claude Opus 4.6 (optional) | Vision analysis + price reasoning |
| Auth | JWT (jjwt library) | Stateless, role-based |
| Containers | Docker Compose | 3 services, shared volume |
| HTTP Client | Axios (frontend), RestTemplate (backend→ML) | |

---

## Claude AI Integration (Optional Toggle)

The ML service supports two analysis modes, configured via `.env`:

### Mode 1: Claude AI (recommended for demo)
Uses Claude Opus 4.6 vision to analyze product images and provide damage assessment + price reasoning in natural language. Much more impressive for a final year presentation.

### Mode 2: Local CNN (offline fallback)
Uses a lightweight PyTorch CNN for damage detection. Works without internet/API keys.

### Configuration (`.env`)
```bash
# AI Provider toggle: "claude" or "local"
AI_PROVIDER=claude

# Option A: Direct Anthropic API
CLAUDE_API_KEY=sk-ant-...

# Option B: Google Vertex AI
CLAUDE_PROVIDER=vertex          # "anthropic" or "vertex"
VERTEX_PROJECT_ID=your-project
VERTEX_REGION=us-east5
GOOGLE_APPLICATION_CREDENTIALS=/app/service-account.json
```

### Claude AI Wrapper (`ml-service/app/services/claude_analyzer.py`)
A unified wrapper that:
1. Accepts product image + metadata
2. Sends to Claude Vision (via Anthropic SDK or Vertex AI)
3. Returns structured JSON: `{damage_score, crack_severity, quality_rating, explanation, suggested_price_range}`
4. Falls back to local CNN if Claude API is unavailable

### What Claude Provides (beyond what CNN can do)
- **Natural language damage descriptions**: "Hairline crack on the top-left corner of the screen, approximately 3cm. Minor scuffing on the back panel."
- **Brand-aware pricing intelligence**: Claude knows market context for iPhone 15 vs Galaxy S24 vs MacBook Air
- **Confidence explanations**: "Price range is wider due to cosmetic damage affecting resale value by ~20%"
- **Fraud detection reasoning**: "Listed as 'Excellent' condition but image shows significant screen damage"

---

## Database Schema (DuckDB)

### V1: Users
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY DEFAULT nextval('user_id_seq'),
    email VARCHAR UNIQUE NOT NULL,
    password_hash VARCHAR NOT NULL,
    full_name VARCHAR NOT NULL,
    role VARCHAR NOT NULL DEFAULT 'BUYER',  -- SELLER, BUYER, ADMIN
    created_at TIMESTAMP DEFAULT current_timestamp
);
```

### V2: Products
```sql
CREATE TABLE products (
    id INTEGER PRIMARY KEY DEFAULT nextval('product_id_seq'),
    seller_id INTEGER REFERENCES users(id),
    title VARCHAR NOT NULL,
    brand VARCHAR NOT NULL,
    model_number VARCHAR,
    category VARCHAR NOT NULL,          -- 'MOBILE', 'LAPTOP'
    usage_years DECIMAL,
    repair_history TEXT,
    accessories TEXT,
    description TEXT,
    image_paths VARCHAR[],              -- DuckDB supports arrays
    status VARCHAR DEFAULT 'PENDING',   -- PENDING, APPROVED, REJECTED, SOLD
    created_at TIMESTAMP DEFAULT current_timestamp
);
```

### V3: Price Predictions
```sql
CREATE TABLE price_predictions (
    id INTEGER PRIMARY KEY DEFAULT nextval('prediction_id_seq'),
    product_id INTEGER REFERENCES products(id),
    damage_score DECIMAL,               -- 0-1 from CNN
    crack_severity DECIMAL,             -- % from CNN
    quality_rating VARCHAR,             -- EXCELLENT/GOOD/FAIR/POOR
    predicted_price_low DECIMAL,
    predicted_price_high DECIMAL,
    confidence_score DECIMAL,
    market_trend VARCHAR,               -- UP, DOWN, STABLE
    analyzed_at TIMESTAMP DEFAULT current_timestamp
);
```

### V4: Seed Data
- Default admin user (admin@resale.ai / admin123)
- Sample products with images for demo

---

## API Endpoints

### Auth Service (`/api/auth`)
| Method | Path | Description |
|--------|------|-------------|
| POST | `/register` | Register new user (seller/buyer) |
| POST | `/login` | Login, returns JWT |
| GET | `/me` | Get current user profile |

### Product Service (`/api/products`)
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/` | Public | List approved products (marketplace) |
| GET | `/{id}` | Public | Product detail with AI insights |
| POST | `/` | Seller | Upload new product + images |
| GET | `/my-listings` | Seller | Seller's own products |
| PUT | `/{id}/status` | Admin | Approve/reject product |
| GET | `/pending` | Admin | List pending products |

### Pricing Service (`/api/pricing`)
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/{productId}/analyze` | Seller | Trigger AI analysis |
| GET | `/{productId}/result` | Public | Get price prediction result |

### ML Service (internal, port 8000)
| Method | Path | Description |
|--------|------|-------------|
| POST | `/analyze` | Receive image, return damage scores |
| POST | `/predict` | Receive metadata + scores, return price range |
| GET | `/health` | Health check |

---

## Development Phases

### Phase 1: Scaffolding & Infrastructure
**Goal**: Project skeleton that builds and runs with `./setup.sh`

- [ ] Create `docker-compose.yml` with 3 services
- [ ] Create `setup.sh` with dependency checks, build, migrate, start
- [ ] Create `.env.example` with JWT secret, service URLs
- [ ] Scaffold Spring Boot project (`pom.xml`, main class, DuckDB config)
- [ ] Scaffold FastAPI project (`main.py`, health endpoint)
- [ ] Scaffold React project (Vite + Tailwind, configured with Atelier theme tokens)
- [ ] Flyway migrations V1-V4
- [ ] Verify all 3 containers start and respond to health checks

### Phase 2: Authentication System
**Goal**: Users can register, login, and get JWT tokens

- [ ] `JwtUtil` — token generation/validation with jjwt
- [ ] `AuthController` — `/register`, `/login`, `/me`
- [ ] `JwtFilter` — Spring Security filter chain
- [ ] `SecurityConfig` — CORS, public vs protected routes
- [ ] `UserRepository` — DuckDB CRUD via JdbcTemplate
- [ ] Frontend: Login page, Register page, AuthContext, protected routes
- [ ] Match Stitch "Login - Predictive Atelier" screen exactly

### Phase 3: Product Service & Seller Dashboard
**Goal**: Sellers can upload products with images

- [ ] `ProductController` — CRUD endpoints
- [ ] `ProductService` — business logic, image storage to `./data/uploads/`
- [ ] `ProductRepository` — DuckDB queries
- [ ] Multi-part file upload handling
- [ ] Frontend: Seller Dashboard matching Stitch "Seller Dashboard & AI Scan"
- [ ] Product upload form with image preview
- [ ] Seller's "My Listings" view

### Phase 4: ML Service — Image Analysis (Claude AI + CNN Fallback)
**Goal**: AI analyzes uploaded product images for damage

- [ ] `claude_analyzer.py` — Claude Vision wrapper with Anthropic SDK + Vertex AI support
- [ ] `analyzer_factory.py` — reads `AI_PROVIDER` env var, returns Claude or CNN analyzer
- [ ] Claude prompt engineering — structured JSON output for damage scores + natural language explanation
- [ ] CNN model architecture (ResNet18-based, local fallback when no API key)
- [ ] Image preprocessing pipeline (OpenCV: resize, normalize)
- [ ] `/analyze` endpoint — accepts image, returns `{damage_score, crack_severity, quality_rating, explanation}`
- [ ] Backend `PricingService` calls ML service via RestTemplate
- [ ] Store results in `price_predictions` table

### Phase 5: Price Prediction
**Goal**: System suggests resale price range

- [ ] Price prediction model (combines: damage score + brand depreciation + usage years + category baseline prices)
- [ ] `/predict` endpoint — returns `{price_low, price_high, confidence, market_trend}`
- [ ] Backend stores prediction and makes it available via API
- [ ] For demo: use a rule-based model with realistic output (brand lookup tables + damage adjustment)

### Phase 6: Marketplace & Buyer Flow
**Goal**: Buyers browse approved products with AI insights

- [ ] Frontend: Marketplace page matching Stitch "Marketplace - AI Insights"
- [ ] Product cards with AI badge (damage score, predicted price)
- [ ] Product detail page with full AI analysis breakdown
- [ ] Search and filter (by category, brand, price range)
- [ ] Glassmorphic AI Insight Rail sidebar

### Phase 7: Admin Portal
**Goal**: Admins review and approve/reject listings

- [ ] Frontend: Admin Login matching Stitch "Admin Login - Secure Portal"
- [ ] Frontend: Admin Portal matching Stitch "Admin Verification Portal"
- [ ] Admin dashboard with pending listings queue
- [ ] Approve/reject workflow with status updates
- [ ] Basic fraud indicators (unusually low damage score + high price request)

### Phase 8: Landing Page & Polish
**Goal**: Public landing page, theme support, final polish

- [ ] Frontend: Landing Page matching Stitch "Landing Page - AI Hero"
- [ ] Hero section with staggered asymmetric layout
- [ ] Feature showcase (CNN analysis, price prediction, marketplace)
- [ ] Dark/light theme toggle (matching Stitch theme support variants)
- [ ] Loading states, error handling, toast notifications
- [ ] Responsive design adjustments
- [ ] Update CLAUDE.md with final build/run commands

---

## setup.sh Specification

```
Usage: ./setup.sh [OPTIONS]

Options:
  --clean     Remove all containers, volumes, rebuild from scratch
  --dev       Start in development mode (hot-reload for frontend)
  --stop      Stop all running services
  --logs      Tail logs from all services

Behavior:
  1. Check: Docker installed and running
  2. Check: docker compose available
  3. Copy .env.example → .env (if missing)
  4. Build all 3 containers (parallel)
  5. Start backend (includes DuckDB + Flyway migrations on startup)
  6. Start ML service
  7. Start frontend
  8. Health check all services (with timeout + retries)
  9. Print access URLs:
     - Frontend:  http://localhost:3000
     - Backend:   http://localhost:8080
     - ML API:    http://localhost:8000/docs
  10. Print default admin credentials
```

Error handling:
- If Docker not installed → print install link, exit 1
- If Docker not running → print "Start Docker Desktop", exit 1
- If port already in use → print which port, suggest `--clean`
- If build fails → print which service failed, show log tail
- Timeout after 120s if health checks don't pass

---

## Verification Plan

After each phase, verify:

1. **Phase 1**: `./setup.sh` runs clean, all 3 containers healthy, `curl localhost:8080/actuator/health`, `curl localhost:8000/health`, `localhost:3000` shows React app
2. **Phase 2**: Register user → login → get JWT → access protected route. Login page matches Stitch design.
3. **Phase 3**: Login as seller → upload product with images → see it in "My Listings". Dashboard matches Stitch.
4. **Phase 4**: Upload product → trigger analyze → get damage scores back from ML service
5. **Phase 5**: Full flow: upload → analyze → predict price → see price range
6. **Phase 6**: Login as buyer → browse marketplace → view product with AI insights
7. **Phase 7**: Login as admin → see pending products → approve/reject → product appears/disappears from marketplace
8. **Phase 8**: Visit landing page → full hero + features → theme toggle works

**End-to-end demo flow**:
1. Visit landing page → click "Get Started"
2. Register as seller → upload iPhone with scratched screen photo
3. AI analyzes: damage_score=0.6, crack_severity=35%, quality=FAIR
4. AI predicts: $280-$340, confidence 82%, market trend STABLE
5. Seller lists product
6. Admin logs in → reviews → approves
7. Buyer browses marketplace → sees iPhone with AI insights → purchases

---

## Critical Files to Create First

1. `docker-compose.yml` — service definitions, volumes, networking
2. `setup.sh` — the single entry point script
3. `.env.example` — environment template
4. `backend/pom.xml` — Maven dependencies (Spring Boot, DuckDB JDBC, jjwt, Flyway)
5. `backend/src/main/resources/application.yml` — DuckDB datasource config
6. `ml-service/requirements.txt` — FastAPI, torch, opencv, uvicorn, anthropic, google-auth
7. `frontend/package.json` — React, Vite, Tailwind, Axios, React Router
8. `frontend/tailwind.config.js` — Predictive Atelier theme tokens
