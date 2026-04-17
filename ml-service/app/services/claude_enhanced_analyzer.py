"""
Claude-Enhanced Analyzer — CNN primary + Claude for rich explanations.

The CNN model does the actual damage scoring. Claude receives the CNN
results + the original image and generates a detailed natural language
explanation. This is an enhancement layer, NOT a replacement for CNN.
"""

import os
import json
import base64
import logging
from app.services.image_processor import CNNAnalyzer

logger = logging.getLogger(__name__)


class ClaudeEnhancedAnalyzer:
    """CNN for scoring + Claude for rich explanations."""

    def __init__(self):
        # Primary: CNN model
        self.cnn = CNNAnalyzer()

        # Enhancement: Claude Vision
        self.provider = os.environ.get("CLAUDE_PROVIDER", "anthropic").lower()
        if self.provider == "vertex":
            self._init_vertex()
        else:
            self._init_anthropic()

    def _init_anthropic(self):
        import anthropic
        api_key = os.environ.get("CLAUDE_API_KEY")
        if not api_key:
            raise ValueError("CLAUDE_API_KEY not set")
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = "claude-opus-4-6"

    def _init_vertex(self):
        import anthropic
        project_id = os.environ.get("VERTEX_PROJECT_ID")
        region = os.environ.get("VERTEX_REGION", "us-east5")
        if not project_id:
            raise ValueError("VERTEX_PROJECT_ID not set")
        self.client = anthropic.AnthropicVertex(project_id=project_id, region=region)
        self.model = "claude-opus-4-6@20250514"

    async def analyze(self, image_bytes: bytes, brand: str, category: str,
                      model_number: str, usage_years: float) -> dict:
        # Step 1: CNN damage detection (primary)
        cnn_result = await self.cnn.analyze(
            image_bytes, brand, category, model_number, usage_years
        )

        # Step 2: Claude enhancement (explanation only)
        try:
            explanation = self._get_claude_explanation(
                image_bytes, brand, category, model_number, usage_years, cnn_result
            )
            cnn_result["explanation"] = explanation
        except Exception as e:
            logger.warning(f"Claude enhancement failed: {e}")
            # CNN explanation is already in result as fallback

        return cnn_result

    def _get_claude_explanation(self, image_bytes: bytes, brand: str,
                                category: str, model_number: str,
                                usage_years: float, cnn_result: dict) -> str:
        image_b64 = base64.standard_b64encode(image_bytes).decode("utf-8")

        media_type = "image/jpeg"
        if image_bytes[:8] == b'\x89PNG\r\n\x1a\n':
            media_type = "image/png"

        prompt = f"""You are an expert product appraiser. Our CNN damage detection model has analyzed this {brand} {category.lower()} and produced these scores:

- Damage Score: {cnn_result['damage_score']} (0=perfect, 1=severely damaged)
- Crack Severity: {cnn_result['crack_severity']}%
- Quality Rating: {cnn_result['quality_rating']}
- Usage: {usage_years} years
- Model: {model_number or 'Unknown'}

Look at the image and provide a 2-3 sentence explanation of the physical condition you observe. Mention specific damage like scratches, cracks, dents, or screen issues if visible. Be factual and concise."""

        response = self.client.messages.create(
            model=self.model,
            max_tokens=200,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "image", "source": {"type": "base64", "media_type": media_type, "data": image_b64}},
                    {"type": "text", "text": prompt},
                ]
            }]
        )

        return response.content[0].text.strip()
