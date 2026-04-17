"""CNN-based image analyzer for product damage detection."""

import logging
from app.models.cnn_model import load_cnn_model, predict_damage

logger = logging.getLogger(__name__)


class CNNAnalyzer:
    """Analyzes product images using the trained CNN model."""

    def __init__(self):
        logger.info("Loading CNN damage detection model...")
        self.model = load_cnn_model()
        logger.info("CNN model ready")

    async def analyze(self, image_bytes: bytes, brand: str, category: str,
                      model_number: str, usage_years: float) -> dict:
        """Analyze image for physical damage using CNN."""
        try:
            result = predict_damage(self.model, image_bytes)

            # Age-based adjustment: older devices may show more wear
            if usage_years > 0:
                age_factor = min(0.15, usage_years * 0.02)
                result["damage_score"] = min(1.0, result["damage_score"] + age_factor)
                result["crack_severity"] = min(100.0, result["crack_severity"] + age_factor * 30)

                # Recalculate quality rating after age adjustment
                score = result["damage_score"]
                if score < 0.2:
                    result["quality_rating"] = "EXCELLENT"
                elif score < 0.4:
                    result["quality_rating"] = "GOOD"
                elif score < 0.7:
                    result["quality_rating"] = "FAIR"
                else:
                    result["quality_rating"] = "POOR"

            result["explanation"] = (
                f"CNN analysis of {brand} {category.lower()}: "
                f"damage score {result['damage_score']:.2f}, "
                f"crack severity {result['crack_severity']:.1f}%, "
                f"rated {result['quality_rating']}."
            )

            return result

        except Exception as e:
            logger.error(f"CNN analysis failed: {e}")
            return {
                "damage_score": 0.5,
                "crack_severity": 10.0,
                "quality_rating": "FAIR",
                "explanation": f"CNN analysis error: {str(e)}",
            }
