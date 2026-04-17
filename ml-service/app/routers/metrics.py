"""
ML Model Metrics Endpoint

GET /metrics  → Evaluates CNN + GNN on their training/test data and returns:
  CNN:  quality classification accuracy, damage MAE, damage R²
  GNN:  trend accuracy, depreciation MAE, depreciation R²
"""

import os
import logging
import numpy as np
import torch
from fastapi import APIRouter
from pathlib import Path

router = APIRouter(tags=["Metrics"])
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent


def _r2_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Compute coefficient of determination R²."""
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - np.mean(y_true)) ** 2)
    if ss_tot < 1e-12:
        return 1.0
    return float(1.0 - ss_res / ss_tot)


def _cnn_metrics() -> dict:
    """Evaluate CNN on all training data. Returns accuracy, MAE, R²."""
    try:
        from app.models.cnn_model import DamageDetectionCNN, WEIGHTS_PATH, QUALITY_CLASSES
        from torchvision import transforms, datasets
        from torch.utils.data import DataLoader
        import csv

        weights_path = Path(WEIGHTS_PATH)
        if not weights_path.exists():
            return {"error": "CNN weights not found — run training first"}

        images_dir = PROJECT_ROOT / "data" / "training" / "cnn" / "images"
        metadata_file = PROJECT_ROOT / "data" / "training" / "cnn" / "metadata.csv"

        if not images_dir.exists():
            return {"error": "CNN training images not found"}

        # ----- Build dataset -----
        val_transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ])

        from app.models.train_cnn import DamageDataset
        dataset = DamageDataset(images_dir, metadata_file, transform=val_transform)

        if len(dataset) == 0:
            return {"error": "No CNN samples found"}

        loader = DataLoader(dataset, batch_size=64, shuffle=False, num_workers=0)

        # ----- Load model -----
        model = DamageDetectionCNN()
        model.load_state_dict(torch.load(weights_path, map_location="cpu", weights_only=True))
        model.eval()

        all_quality_pred = []
        all_quality_true = []
        all_dmg_pred = []
        all_dmg_true = []

        with torch.no_grad():
            for images, damage, crack, quality in loader:
                dmg_pred, crack_pred, qual_pred = model(images)
                all_quality_pred.extend(qual_pred.argmax(dim=1).tolist())
                all_quality_true.extend(quality.tolist())
                all_dmg_pred.extend(dmg_pred.squeeze(1).tolist())
                all_dmg_true.extend(damage.squeeze(1).tolist())

        y_true_q = np.array(all_quality_true)
        y_pred_q = np.array(all_quality_pred)
        y_true_d = np.array(all_dmg_true)
        y_pred_d = np.array(all_dmg_pred)

        accuracy = float(np.mean(y_true_q == y_pred_q))
        dmg_mae = float(np.mean(np.abs(y_true_d - y_pred_d)))
        dmg_r2 = _r2_score(y_true_d, y_pred_d)

        # Per-class accuracy
        per_class = {}
        for i, cls in enumerate(QUALITY_CLASSES):
            mask = y_true_q == i
            if mask.sum() > 0:
                per_class[cls] = round(float(np.mean(y_pred_q[mask] == i)), 4)

        return {
            "quality_classification": {
                "accuracy": round(accuracy, 4),
                "per_class_accuracy": per_class,
                "samples": int(len(y_true_q)),
            },
            "damage_score_regression": {
                "mae": round(dmg_mae, 4),
                "r2": round(dmg_r2, 4),
                "samples": int(len(y_true_d)),
            },
        }

    except Exception as e:
        logger.exception("CNN metrics error")
        return {"error": str(e)}


def _gnn_metrics() -> dict:
    """Evaluate GNN on all brand data. Returns trend accuracy, MAE, R²."""
    try:
        from app.models.gnn_model import load_gnn_model, WEIGHTS_PATH, TREND_LABELS
        from app.models.train_gnn import load_data_from_csv, build_graph_from_data, compute_ground_truth

        weights_path = Path(WEIGHTS_PATH)
        if not weights_path.exists():
            return {"error": "GNN weights not found — run training first"}

        brand_specs, edges_data, price_data = load_data_from_csv()
        features, adj, node_index, brands = build_graph_from_data(brand_specs, edges_data)
        brand_indices, gt_depreciation, gt_trend, gt_price = compute_ground_truth(
            brand_specs, brands, node_index
        )

        model, _, _, _ = load_gnn_model()
        model.eval()

        with torch.no_grad():
            _, dep_pred, trend_logits, price_pred = model(features, adj)

        # Extract brand-level predictions
        dep_p = dep_pred[brand_indices].squeeze(1).numpy()
        dep_t = gt_depreciation.squeeze(1).numpy()
        trend_p = trend_logits[brand_indices].argmax(dim=1).numpy()
        trend_t = gt_trend.numpy()
        price_p = price_pred[brand_indices].squeeze(1).numpy()
        price_t = gt_price.squeeze(1).numpy()

        trend_accuracy = float(np.mean(trend_p == trend_t))
        dep_mae = float(np.mean(np.abs(dep_p - dep_t)))
        dep_r2 = _r2_score(dep_t, dep_p)
        price_mae = float(np.mean(np.abs(price_p - price_t)))
        price_r2 = _r2_score(price_t, price_p)

        # Per-brand detail
        per_brand = []
        for i, brand in enumerate(brands):
            per_brand.append({
                "brand": brand,
                "trend_pred": TREND_LABELS[int(trend_p[i])],
                "trend_true": TREND_LABELS[int(trend_t[i])],
                "dep_pred": round(float(dep_p[i]), 4),
                "dep_true": round(float(dep_t[i]), 4),
            })

        return {
            "trend_classification": {
                "accuracy": round(trend_accuracy, 4),
                "brands_evaluated": int(len(brands)),
            },
            "depreciation_regression": {
                "mae": round(dep_mae, 4),
                "r2": round(dep_r2, 4),
            },
            "price_factor_regression": {
                "mae": round(price_mae, 4),
                "r2": round(price_r2, 4),
            },
            "per_brand": per_brand,
        }

    except Exception as e:
        logger.exception("GNN metrics error")
        return {"error": str(e)}


@router.get("/metrics")
async def get_model_metrics():
    """
    Evaluate both ML models and return performance metrics.

    CNN metrics (damage detection):
      - quality_classification.accuracy  — overall accuracy on quality grades
      - quality_classification.per_class_accuracy
      - damage_score_regression.mae     — Mean Absolute Error on damage score (0-1)
      - damage_score_regression.r2      — R² coefficient of determination

    GNN metrics (market intelligence):
      - trend_classification.accuracy   — UP/STABLE/DOWN prediction accuracy
      - depreciation_regression.mae     — MAE on annual depreciation rate
      - depreciation_regression.r2      — R² on depreciation prediction
      - price_factor_regression.mae/r2  — Price retention factor metrics
    """
    import asyncio
    loop = asyncio.get_event_loop()
    cnn = await loop.run_in_executor(None, _cnn_metrics)
    gnn = await loop.run_in_executor(None, _gnn_metrics)

    return {
        "cnn_damage_detection": cnn,
        "gnn_market_intelligence": gnn,
    }
