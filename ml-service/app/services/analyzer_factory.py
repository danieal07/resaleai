"""
Analyzer Factory — selects the AI pipeline based on configuration.

Primary: CNN (local damage detection model)
Optional Enhancement: Claude AI (adds natural language explanations)

Set AI_PROVIDER in .env:
  - "local"  → CNN only (default, works offline)
  - "claude" → CNN + Claude enhancement (richer explanations, requires API key)
"""

import os
import logging

logger = logging.getLogger(__name__)

_analyzer = None


def get_analyzer():
    global _analyzer
    if _analyzer is not None:
        return _analyzer

    provider = os.environ.get("AI_PROVIDER", "local").lower()

    if provider == "claude":
        try:
            from app.services.claude_enhanced_analyzer import ClaudeEnhancedAnalyzer
            _analyzer = ClaudeEnhancedAnalyzer()
            logger.info("Using CNN + Claude enhanced analyzer")
        except Exception as e:
            logger.warning(f"Failed to init Claude enhancement: {e}. Using CNN only.")
            from app.services.image_processor import CNNAnalyzer
            _analyzer = CNNAnalyzer()
    else:
        from app.services.image_processor import CNNAnalyzer
        _analyzer = CNNAnalyzer()
        logger.info("Using CNN analyzer (local)")

    return _analyzer
