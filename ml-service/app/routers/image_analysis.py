from fastapi import APIRouter, File, UploadFile, Form
from app.services.analyzer_factory import get_analyzer

router = APIRouter()


@router.post("/analyze")
async def analyze_image(
    file: UploadFile = File(...),
    brand: str = Form(""),
    category: str = Form(""),
    model_number: str = Form(""),
    usage_years: str = Form("0"),
):
    """Analyze a product image for damage and condition assessment."""
    image_bytes = await file.read()

    analyzer = get_analyzer()
    result = await analyzer.analyze(
        image_bytes=image_bytes,
        brand=brand,
        category=category,
        model_number=model_number,
        usage_years=float(usage_years) if usage_years else 0,
    )

    return result
