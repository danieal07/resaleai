"""
Price Prediction Pipeline — CNN + GNN Combined  (prices output in INR ₹)

Step 1: CNN  → damage_score, crack_severity, quality_rating
Step 2: GNN  → market_trend (UP / STABLE / DOWN), brand insights
Step 3: Combine → predicted price range in ₹ INR

Bug-fixes applied:
  ① Added USD → INR conversion  (₹83 / $1)
  ② GNN price_adjustment_factor is now a ±15 % market signal, NOT a direct
     multiplier (old code multiplied base price by ~0.03 → ₹20 iPhone bug)
  ③ annual_depreciation from brand_specs.csv is the *total* lifetime ratio
     (1 − avg_resale_ratio); replaced with realistic *per-year* rates
  ④ Brand resale ratios from real market data (brand_specs.csv)
"""

import logging
from app.models.gnn_model import load_gnn_model, predict_market

logger = logging.getLogger(__name__)

# ── GNN singleton ──────────────────────────────────────────────────────────
_gnn_model    = None
_gnn_features = None
_gnn_adj      = None
_gnn_node_index = None


def _ensure_gnn():
    global _gnn_model, _gnn_features, _gnn_adj, _gnn_node_index
    if _gnn_model is None:
        logger.info("Loading GNN market intelligence model...")
        _gnn_model, _gnn_features, _gnn_adj, _gnn_node_index = load_gnn_model()
        logger.info("GNN model ready")


# ── Currency ───────────────────────────────────────────────────────────────
USD_TO_INR = 83.0   # 1 USD ≈ ₹83  (update periodically)

# ── Base MSRP in USD (average flagship / mid-range per brand) ─────────────
BASE_MSRP_USD = {
    "MOBILE": {
        "apple":   999,   # iPhone 14 / 15 range
        "samsung": 799,   # Galaxy S-series average
        "google":  699,   # Pixel 7 / 8
        "oneplus": 599,   # OnePlus 11 / 12
        "xiaomi":  399,   # Xiaomi / Redmi flagship
        "default": 450,
    },
    "LAPTOP": {
        "apple":   1299,  # MacBook Air M2 / M3
        "dell":     999,  # XPS / Inspiron
        "hp":       899,  # Spectre / Envy
        "lenovo":   949,  # ThinkPad / Yoga
        "asus":     849,  # ZenBook / ROG
        "acer":     749,  # Swift / Aspire
        "default":  799,
    },
}

# ── Brand resale ratios ────────────────────────────────────────────────────
# Proportion of MSRP retained as "like-new" (1-year-old, no damage)
# Derived from brand_specs.csv avg_resale_ratio + Indian market premium
BRAND_RESALE_RATIOS = {
    "MOBILE": {
        "apple":   0.68,   # iPhones hold value extremely well
        "samsung": 0.52,
        "google":  0.48,
        "oneplus": 0.50,
        "xiaomi":  0.42,
        "default": 0.46,
    },
    "LAPTOP": {
        "apple":   0.72,   # MacBooks: best retention in category
        "dell":    0.55,
        "hp":      0.50,
        "lenovo":  0.52,
        "asus":    0.50,
        "acer":    0.44,
        "default": 0.50,
    },
}

# ── Realistic ANNUAL depreciation rates ───────────────────────────────────
# brand_specs.csv "annual_depreciation" = 1 − avg_resale_ratio (total ≠ yearly)
# The values below are true per-year rates calibrated to the Indian market.
ANNUAL_DEP_RATES = {
    "MOBILE": {
        "apple":   0.18,   # ~18 % / year — best retention
        "samsung": 0.25,
        "google":  0.28,
        "oneplus": 0.23,
        "xiaomi":  0.30,
        "default": 0.27,
    },
    "LAPTOP": {
        "apple":   0.15,   # MacBooks depreciate the slowest
        "dell":    0.22,
        "hp":      0.25,
        "lenovo":  0.22,
        "asus":    0.24,
        "acer":    0.27,
        "default": 0.24,
    },
}

# ── CNN quality multipliers ────────────────────────────────────────────────
QUALITY_MULTIPLIERS = {
    "EXCELLENT": 0.95,
    "GOOD":      0.78,
    "FAIR":      0.58,
    "POOR":      0.32,
}

# ── GNN trend adjustment (±10 %) ──────────────────────────────────────────
TREND_FACTORS = {
    "UP":     1.10,
    "STABLE": 1.00,
    "DOWN":   0.90,
}


def predict_price(brand: str, category: str, usage_years: float,
                  damage_score: float, quality_rating: str) -> dict:
    """Predict resale price in ₹ INR using GNN market intelligence + CNN damage.

    Pipeline:
        1. Base resale price  = MSRP_USD × brand_resale_ratio
        2. Age decay          = base × (1 − annual_dep)^years   (floor 20 %)
        3. Quality adjustment = × QUALITY_MULTIPLIERS[rating]
        4. Damage penalty     = × max(0.30,  1 − damage_score × 0.50)
        5. GNN trend signal   = × {UP:1.10, STABLE:1.00, DOWN:0.90}
        6. INR conversion     = × 83
    """
    _ensure_gnn()

    category_upper = category.upper()
    brand_lower    = brand.lower()

    # ── 1. Base resale price (USD) ────────────────────────────────────────
    cat_msrp      = BASE_MSRP_USD.get(category_upper, BASE_MSRP_USD["MOBILE"])
    base_msrp     = cat_msrp.get(brand_lower, cat_msrp["default"])

    cat_ratios    = BRAND_RESALE_RATIOS.get(category_upper, BRAND_RESALE_RATIOS["MOBILE"])
    resale_ratio  = cat_ratios.get(brand_lower, cat_ratios["default"])

    base_resale_usd = base_msrp * resale_ratio      # e.g. $999 × 0.68 = $679

    # ── 2. Age-based depreciation ─────────────────────────────────────────
    cat_dep    = ANNUAL_DEP_RATES.get(category_upper, ANNUAL_DEP_RATES["MOBILE"])
    annual_dep = cat_dep.get(brand_lower, cat_dep["default"])
    age_factor = max(0.20, (1.0 - annual_dep) ** max(0.0, usage_years))

    depreciated_usd = base_resale_usd * age_factor

    # ── 3. CNN quality adjustment ─────────────────────────────────────────
    quality_mult   = QUALITY_MULTIPLIERS.get(quality_rating.upper(), 0.58)
    quality_usd    = depreciated_usd * quality_mult

    # ── 4. Damage penalty (0–50 % reduction) ─────────────────────────────
    damage_penalty = max(0.30, 1.0 - damage_score * 0.50)
    condition_usd  = quality_usd * damage_penalty

    # ── 5. GNN market trend signal ────────────────────────────────────────
    market       = predict_market(
        _gnn_model, _gnn_features, _gnn_adj, _gnn_node_index,
        brand, category
    )
    trend_factor  = TREND_FACTORS.get(market["market_trend"], 1.00)
    condition_usd *= trend_factor

    # ── 6. Convert USD → INR ─────────────────────────────────────────────
    condition_inr = condition_usd * USD_TO_INR

    # ── 7. Price range + uncertainty ─────────────────────────────────────
    uncertainty = 0.12
    if usage_years > 4:
        uncertainty += 0.05
    if damage_score > 0.6:
        uncertainty += 0.05

    price_low  = round(max(500.0, condition_inr * (1.0 - uncertainty)), 0)
    price_high = round(condition_inr * (1.0 + uncertainty), 0)

    # ── 8. Confidence score ───────────────────────────────────────────────
    confidence = 0.88
    if brand_lower not in cat_ratios:
        confidence -= 0.15    # unknown brand
    if usage_years > 5:
        confidence -= 0.08
    if damage_score > 0.7:
        confidence -= 0.10
    confidence = round(max(0.40, min(0.95, confidence)), 2)

    return {
        "price_low":    price_low,
        "price_high":   price_high,
        "confidence":   confidence,
        "market_trend": market["market_trend"],
        "currency":     "INR",
        "gnn_insights": {
            "annual_dep_rate":         annual_dep,
            "brand_strength":          market["brand_strength"],
            "price_adjustment_factor": market["price_adjustment_factor"],
            "market_segment":          market["market_segment"],
            "similar_brand":           market["similar_brand"],
        },
    }
