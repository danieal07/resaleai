import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Pre-load models on startup
    logger.info("Initializing ML models...")
    from app.services.analyzer_factory import get_analyzer
    from app.services.predictor import _ensure_gnn
    get_analyzer()   # Load CNN
    _ensure_gnn()    # Load GNN
    logger.info("All ML models loaded")
    yield


app = FastAPI(
    title="AI Resale Intelligence - ML Service",
    description="CNN Image Analysis + GNN Market Intelligence + Price Prediction",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

from app.routers import image_analysis, price_prediction, metrics
app.include_router(image_analysis.router)
app.include_router(price_prediction.router)
app.include_router(metrics.router)


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "ml-service", "models": ["CNN", "GNN-GraphSAGE"]}
