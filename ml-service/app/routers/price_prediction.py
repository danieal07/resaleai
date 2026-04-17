from fastapi import APIRouter
from pydantic import BaseModel
from app.services.predictor import predict_price

router = APIRouter()


class PredictionRequest(BaseModel):
    brand: str
    category: str
    usage_years: float = 0
    damage_score: float = 0.5
    quality_rating: str = "FAIR"


@router.post("/predict")
async def predict(request: PredictionRequest):
    """Predict resale price using CNN damage scores + GNN market intelligence."""
    result = predict_price(
        brand=request.brand,
        category=request.category,
        usage_years=request.usage_years,
        damage_score=request.damage_score,
        quality_rating=request.quality_rating,
    )
    return result
