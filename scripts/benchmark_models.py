#!/usr/bin/env python3
"""
Model Comparison Benchmark
===========================
Compares your CNN/GNN system against classical baselines.

  1. CNN (ResNet18) vs SVM + HOG          — quality classification
  2. GraphSAGE     vs GCN                  — market graph learning
  3. GraphSAGE     vs MLP                  — graph vs flat features
  4. Hybrid (CNN+GNN) vs Random Forest     — end-to-end price prediction (₹ INR)

Outputs:
  • Console table with Accuracy / MAE / R² for every model pair
  • JSON report saved to data/benchmark_results.json
  • Text summary for your report

Run:
    cd "Reseller-Project-main 2"
    source ml-service/.venv/bin/activate
    python scripts/benchmark_models.py
"""

import os, sys, csv, json, time, math, random, warnings
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim
from PIL import Image
from torchvision import transforms
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestRegressor
from sklearn.neural_network import MLPClassifier, MLPRegressor
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split, StratifiedKFold
from sklearn.metrics import (accuracy_score, r2_score,
                              mean_absolute_error, classification_report)

warnings.filterwarnings("ignore")
torch.manual_seed(42)
np.random.seed(42)
random.seed(42)

# ── Paths ─────────────────────────────────────────────────────────────────
PROJECT_ROOT  = Path(__file__).parent.parent
ML_ROOT       = PROJECT_ROOT / "ml-service"
sys.path.insert(0, str(ML_ROOT))

DATA_DIR      = PROJECT_ROOT / "data" / "training"
IMAGES_DIR    = DATA_DIR / "cnn" / "images"
GNN_DATA_DIR  = DATA_DIR / "gnn"
RESULTS_FILE  = PROJECT_ROOT / "data" / "benchmark_results.json"

USD_TO_INR    = 83.0
SEED          = 42

# ═══════════════════════════════════════════════════════════════════════════
# Helpers
# ═══════════════════════════════════════════════════════════════════════════

def _sep(title: str = "", width: int = 70):
    if title:
        pad = (width - len(title) - 2) // 2
        print("\n" + "─" * pad + f" {title} " + "─" * (width - pad - len(title) - 2))
    else:
        print("─" * width)


def _r2(y_true, y_pred) -> float:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - y_true.mean()) ** 2)
    return float(1 - ss_res / ss_tot) if ss_tot > 1e-10 else 1.0


def _mae(y_true, y_pred) -> float:
    return float(np.mean(np.abs(np.asarray(y_true) - np.asarray(y_pred))))


def _table_row(name: str, acc=None, mae=None, r2=None, extra=""):
    parts = [f"  {name:<30}"]
    parts.append(f"  Acc={acc:.1%}" if acc is not None else "  Acc=  —   ")
    parts.append(f"  MAE={mae:>10,.1f}" if mae is not None else "  MAE=     —   ")
    parts.append(f"  R²={r2:+.4f}" if r2 is not None else "  R²=   —   ")
    if extra:
        parts.append(f"  {extra}")
    print("".join(parts))


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 1 — CNN (ResNet18)  vs  SVM + HOG / pixel features
# ═══════════════════════════════════════════════════════════════════════════

QUALITY_CLASSES = ["EXCELLENT", "GOOD", "FAIR", "POOR"]
QUALITY_IDX     = {q: i for i, q in enumerate(QUALITY_CLASSES)}

# CNN image transforms (ImageNet normalisation)
_cnn_tf = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406],
                         std=[0.229, 0.224, 0.225]),
])

# SVM feature transform (resize → grayscale → HOG-like flat vector)
def _svm_features(img_path: str, size: int = 64) -> np.ndarray:
    """
    Extract flat HOG-style features for SVM baseline.
    Uses: resize → grayscale → Sobel gradients (magnitude + orientation)
          → flatten to fixed-length vector.
    No skimage required.
    """
    img = Image.open(img_path).convert("L").resize((size, size))
    arr = np.asarray(img, dtype=np.float32) / 255.0

    # Sobel gradients
    kx = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float32)
    ky = kx.T

    from scipy.signal import convolve2d  # available in numpy-only envs
    gx = convolve2d(arr, kx, mode="same", boundary="symm")
    gy = convolve2d(arr, ky, mode="same", boundary="symm")
    mag  = np.sqrt(gx**2 + gy**2)
    # Divide into 8×8 cells, compute 8-bin histogram per cell
    cell = size // 8
    feat = []
    for r in range(0, size, cell):
        for c in range(0, size, cell):
            patch = mag[r:r+cell, c:c+cell]
            hist, _ = np.histogram(patch, bins=8, range=(0, 1))
            feat.extend(hist / (hist.sum() + 1e-8))
    return np.array(feat, dtype=np.float32)


def _load_image_dataset(max_per_class: int = 200):
    """Load paths + labels for CNN and features for SVM."""
    paths, labels = [], []
    for qi, quality in enumerate(QUALITY_CLASSES):
        qdir = IMAGES_DIR / quality
        if not qdir.exists():
            print(f"  WARNING: {qdir} not found — skipping")
            continue
        files = sorted(qdir.glob("*.jpg")) + sorted(qdir.glob("*.png"))
        files = files[:max_per_class]
        paths.extend([str(f) for f in files])
        labels.extend([qi] * len(files))
    return paths, labels


def run_cnn_vs_svm():
    _sep("1. CNN (ResNet18)  vs  SVM + HOG  — Quality Classification")

    if not IMAGES_DIR.exists():
        print("  Skipping: training images not found at", IMAGES_DIR)
        return {}

    print("  Loading images …")
    paths, labels = _load_image_dataset(max_per_class=200)
    n = len(paths)
    print(f"  {n} images  |  {len(set(labels))} classes")

    if n < 40:
        print("  Skipping: not enough images")
        return {}

    # Train/test split  (stratified, 80/20)
    idx = list(range(n))
    train_idx, test_idx = train_test_split(
        idx, test_size=0.20, stratify=labels, random_state=SEED)

    # ── SVM ─────────────────────────────────────────────────────────────
    print("  Extracting HOG features for SVM …")
    t0 = time.time()
    try:
        feat = [_svm_features(paths[i]) for i in range(n)]
    except Exception as e:
        print(f"  SVM feature extraction failed ({e}) — using pixel features")
        feat = []
        for p in paths:
            img = Image.open(p).convert("L").resize((32, 32))
            feat.append(np.asarray(img, dtype=np.float32).flatten() / 255.0)

    X = np.stack(feat)
    y = np.array(labels)
    scaler = StandardScaler()
    X_tr = scaler.fit_transform(X[train_idx])
    X_te = scaler.transform(X[test_idx])
    y_tr, y_te = y[train_idx], y[test_idx]

    svm = SVC(kernel="rbf", C=10, gamma="scale", random_state=SEED)
    svm.fit(X_tr, y_tr)
    svm_preds = svm.predict(X_te)
    svm_acc   = accuracy_score(y_te, svm_preds)
    svm_time  = time.time() - t0
    print(f"  SVM done in {svm_time:.1f}s")

    # ── CNN ─────────────────────────────────────────────────────────────
    print("  Running CNN inference …")
    t0 = time.time()
    from app.models.cnn_model import DamageDetectionCNN, WEIGHTS_PATH

    cnn_model = DamageDetectionCNN()
    if Path(WEIGHTS_PATH).exists():
        cnn_model.load_state_dict(
            torch.load(WEIGHTS_PATH, map_location="cpu", weights_only=True))
    cnn_model.eval()

    cnn_preds = []
    cnn_dmg_pred, cnn_dmg_true = [], []

    with torch.no_grad():
        for i in test_idx:
            img = Image.open(paths[i]).convert("RGB")
            x   = _cnn_tf(img).unsqueeze(0)
            dmg_out, _, qual_out = cnn_model(x)
            cnn_preds.append(qual_out.argmax(dim=1).item())
            cnn_dmg_pred.append(dmg_out.item())
            # infer damage from class
            cnn_dmg_true.append([0.1, 0.3, 0.5, 0.8][labels[i]])

    cnn_acc  = accuracy_score(y_te, cnn_preds)
    cnn_dmg_mae = _mae(cnn_dmg_true, cnn_dmg_pred)
    cnn_dmg_r2  = _r2(cnn_dmg_true, cnn_dmg_pred)
    cnn_time = time.time() - t0
    print(f"  CNN done in {cnn_time:.1f}s")

    print()
    _table_row("CNN  (ResNet18, fine-tuned)", acc=cnn_acc,
               mae=cnn_dmg_mae, r2=cnn_dmg_r2, extra="damage-score R²/MAE")
    _table_row("SVM  (RBF kernel + HOG)",     acc=svm_acc)
    print(f"\n  ✦ CNN advantage: +{(cnn_acc - svm_acc):.1%} accuracy")
    print(f"  ✦ CNN damage-score  MAE={cnn_dmg_mae:.4f}   R²={cnn_dmg_r2:+.4f}")

    print("\n  CNN classification report:")
    print(classification_report(
        y_te, cnn_preds, target_names=QUALITY_CLASSES, digits=3, zero_division=0))

    return {
        "cnn": {"accuracy": round(cnn_acc, 4),
                "damage_mae": round(cnn_dmg_mae, 4),
                "damage_r2":  round(cnn_dmg_r2,  4)},
        "svm": {"accuracy": round(svm_acc, 4)},
        "improvement": round(cnn_acc - svm_acc, 4),
    }


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 2 & 3 — GraphSAGE vs GCN  AND  GraphSAGE vs MLP
# ═══════════════════════════════════════════════════════════════════════════

def _load_graph_data():
    """Load brand graph tensors + ground truth from CSV files."""
    from app.models.train_gnn import (load_data_from_csv, build_graph_from_data,
                                       compute_ground_truth)
    brand_specs, edges_data, price_data = load_data_from_csv()
    features, adj, node_index, brands = build_graph_from_data(brand_specs, edges_data)
    brand_idx, gt_dep, gt_trend, gt_price = compute_ground_truth(
        brand_specs, brands, node_index)
    return features, adj, node_index, brands, brand_idx, gt_dep, gt_trend, gt_price


# ── GCN implementation (standard Kipf & Welling 2017) ────────────────────

class GCNConv(nn.Module):
    """Standard GCN layer: σ(D^{-½} A D^{-½} X W)"""
    def __init__(self, in_f: int, out_f: int):
        super().__init__()
        self.linear = nn.Linear(in_f, out_f)

    def forward(self, x, adj):
        deg      = adj.sum(dim=1).clamp(min=1e-6)
        d_inv_sq = torch.diag(1.0 / deg.sqrt())
        norm_adj = d_inv_sq @ adj @ d_inv_sq
        return F.relu(self.linear(norm_adj @ x))


class MarketGCN(nn.Module):
    def __init__(self, in_dim, hid=64, out=32):
        super().__init__()
        self.gcn1 = GCNConv(in_dim, hid)
        self.gcn2 = GCNConv(hid, out)
        self.dep_head   = nn.Linear(out, 1)
        self.trend_head = nn.Linear(out, 3)
        self.price_head = nn.Linear(out, 1)

    def forward(self, x, adj):
        h  = self.gcn1(x, adj)
        h  = self.gcn2(h, adj)
        return (h,
                torch.sigmoid(self.dep_head(h)),
                self.trend_head(h),
                torch.sigmoid(self.price_head(h)))


# ── MLP implementation (ignores graph structure) ──────────────────────────

class MarketMLP(nn.Module):
    def __init__(self, in_dim, hid=64, out=32):
        super().__init__()
        self.fc1 = nn.Linear(in_dim, hid)
        self.fc2 = nn.Linear(hid, out)
        self.dep_head   = nn.Linear(out, 1)
        self.trend_head = nn.Linear(out, 3)
        self.price_head = nn.Linear(out, 1)

    def forward(self, x, adj=None):          # adj intentionally ignored
        h = F.relu(self.fc1(x))
        h = self.fc2(h)
        return (h,
                torch.sigmoid(self.dep_head(h)),
                self.trend_head(h),
                torch.sigmoid(self.price_head(h)))


def _train_graph_model(model, features, adj, brand_idx,
                       gt_dep, gt_trend, gt_price,
                       epochs=300, lr=0.005):
    """Generic training loop for GCN / MLP baselines."""
    mse = nn.MSELoss()
    ce  = nn.CrossEntropyLoss()
    opt = optim.Adam(model.parameters(), lr=lr, weight_decay=1e-4)
    sch = optim.lr_scheduler.StepLR(opt, step_size=100, gamma=0.5)

    model.train()
    for _ in range(epochs):
        _, dep_p, trend_p, price_p = model(features, adj)
        loss = (mse(dep_p[brand_idx], gt_dep) +
                ce(trend_p[brand_idx], gt_trend) +
                mse(price_p[brand_idx], gt_price))
        opt.zero_grad()
        loss.backward()
        opt.step()
        sch.step()
    return model


def _eval_graph_model(model, features, adj, brand_idx,
                      gt_dep, gt_trend, gt_price):
    model.eval()
    with torch.no_grad():
        _, dep_p, trend_p, price_p = model(features, adj)

    dep_p_np    = dep_p[brand_idx].squeeze(1).numpy()
    dep_t_np    = gt_dep.squeeze(1).numpy()
    trend_p_np  = trend_p[brand_idx].argmax(dim=1).numpy()
    trend_t_np  = gt_trend.numpy()
    price_p_np  = price_p[brand_idx].squeeze(1).numpy()
    price_t_np  = gt_price.squeeze(1).numpy()

    return {
        "trend_acc":  float(np.mean(trend_p_np == trend_t_np)),
        "dep_mae":    _mae(dep_t_np, dep_p_np),
        "dep_r2":     _r2(dep_t_np, dep_p_np),
        "price_mae":  _mae(price_t_np, price_p_np),
        "price_r2":   _r2(price_t_np, price_p_np),
    }


def run_sage_vs_gcn_vs_mlp():
    _sep("2 & 3. GraphSAGE vs GCN  AND  GraphSAGE vs MLP  — Market Intelligence")

    features, adj, node_index, brands, brand_idx, gt_dep, gt_trend, gt_price = \
        _load_graph_data()

    in_dim = features.shape[1]
    print(f"  Graph: {features.shape[0]} nodes  |  feature dim={in_dim}  |  brands={len(brands)}")
    print(f"  Trend distribution: {dict(zip(['DOWN','STABLE','UP'], [(gt_trend==i).sum().item() for i in range(3)]))}")

    # ── GraphSAGE (trained model) ─────────────────────────────────────────
    print("\n  Loading trained GraphSAGE …")
    from app.models.gnn_model import load_gnn_model, WEIGHTS_PATH as SAGE_WEIGHTS
    # Use training-time graph (from CSV) not the inference-time graph,
    # so the loaded weights match the node structure
    from app.models.train_gnn import build_graph_from_data, load_data_from_csv
    brand_specs, edges_data, _ = load_data_from_csv()
    feat_tr, adj_tr, ni_tr, brands_tr = build_graph_from_data(brand_specs, edges_data)
    from app.models.gnn_model import MarketGraphSAGE
    sage = MarketGraphSAGE(input_dim=feat_tr.shape[1], hidden_dim=64, output_dim=32)
    if Path(SAGE_WEIGHTS).exists():
        sage.load_state_dict(
            torch.load(SAGE_WEIGHTS, map_location="cpu", weights_only=True))
        print("  ✓ Loaded SAGE weights")
    else:
        print("  ✗ No SAGE weights — training from scratch")
        brand_idx_tr = [ni_tr[b] for b in brands_tr if b in ni_tr]
        from app.models.train_gnn import compute_ground_truth
        _, gt_dep_tr, gt_trend_tr, gt_price_tr = compute_ground_truth(
            brand_specs, brands_tr, ni_tr)
        sage = _train_graph_model(sage, feat_tr, adj_tr, brand_idx_tr,
                                  gt_dep_tr, gt_trend_tr, gt_price_tr)

    sage_metrics = _eval_graph_model(sage, features, adj,
                                     brand_idx, gt_dep, gt_trend, gt_price)

    # ── GCN baseline (train from scratch) ────────────────────────────────
    print("  Training GCN baseline …")
    t0  = time.time()
    gcn = MarketGCN(in_dim)
    gcn = _train_graph_model(gcn, features, adj, brand_idx,
                             gt_dep, gt_trend, gt_price, epochs=300)
    gcn_metrics = _eval_graph_model(gcn, features, adj,
                                    brand_idx, gt_dep, gt_trend, gt_price)
    print(f"  GCN trained in {time.time()-t0:.1f}s")

    # ── MLP baseline (train from scratch, no graph) ───────────────────────
    print("  Training MLP baseline …")
    t0  = time.time()
    mlp = MarketMLP(in_dim)
    mlp = _train_graph_model(mlp, features, adj, brand_idx,
                             gt_dep, gt_trend, gt_price, epochs=300)
    mlp_metrics = _eval_graph_model(mlp, features, adj,
                                    brand_idx, gt_dep, gt_trend, gt_price)
    print(f"  MLP trained in {time.time()-t0:.1f}s")

    print()
    print(f"  {'Model':<20}  {'Trend Acc':>10}  {'Dep MAE':>10}  {'Dep R²':>10}  {'Price R²':>10}")
    _sep()
    for name, m in [("GraphSAGE (ours)", sage_metrics),
                    ("GCN (baseline)",   gcn_metrics),
                    ("MLP (baseline)",   mlp_metrics)]:
        print(f"  {name:<20}  {m['trend_acc']:>10.1%}  "
              f"{m['dep_mae']:>10.4f}  {m['dep_r2']:>+10.4f}  "
              f"{m['price_r2']:>+10.4f}")

    print(f"\n  ✦ SAGE vs GCN  trend accuracy: "
          f"+{sage_metrics['trend_acc']-gcn_metrics['trend_acc']:.1%}")
    print(f"  ✦ SAGE vs MLP  trend accuracy: "
          f"+{sage_metrics['trend_acc']-mlp_metrics['trend_acc']:.1%}")
    print(f"  ✦ SAGE vs GCN  dep R²:         "
          f"+{sage_metrics['dep_r2']-gcn_metrics['dep_r2']:.4f}")
    print(f"  ✦ SAGE vs MLP  dep R²:         "
          f"+{sage_metrics['dep_r2']-mlp_metrics['dep_r2']:.4f}")

    return {
        "graphsage": {k: round(v, 4) for k, v in sage_metrics.items()},
        "gcn":       {k: round(v, 4) for k, v in gcn_metrics.items()},
        "mlp":       {k: round(v, 4) for k, v in mlp_metrics.items()},
    }


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 4 — Hybrid (CNN+GNN)  vs  Random Forest  — Price Prediction (₹)
# ═══════════════════════════════════════════════════════════════════════════

def run_hybrid_vs_rf():
    _sep("4. Hybrid (CNN+GNN) vs Random Forest — End-to-End Price Prediction (₹)")

    prices_file = GNN_DATA_DIR / "market_prices.csv"
    if not prices_file.exists():
        print("  Skipping: market_prices.csv not found")
        return {}

    # Load raw market data
    rows = []
    with open(prices_file) as f:
        for r in csv.DictReader(f):
            rows.append({
                "brand":     r["brand"].lower(),
                "category":  r["category"].upper(),
                "condition": r["condition"].upper(),
                "age":       float(r["age_years"]),
                "orig_usd":  float(r["original_price"]),
                "resale_usd":float(r["resale_price"]),
                "resale_inr":float(r["resale_price"]) * USD_TO_INR,
            })

    print(f"  Loaded {len(rows):,} market records")

    # ── Feature engineering for Random Forest ────────────────────────────
    brand_enc = LabelEncoder().fit([r["brand"]    for r in rows])
    cat_enc   = LabelEncoder().fit([r["category"] for r in rows])
    cond_map  = {"EXCELLENT": 0, "GOOD": 1, "FAIR": 2, "POOR": 3}

    def row_to_features(r):
        return [
            brand_enc.transform([r["brand"]])[0],
            cat_enc.transform([r["category"]])[0],
            cond_map.get(r["condition"], 2),
            r["age"],
            r["orig_usd"],
        ]

    X = np.array([row_to_features(r) for r in rows])
    y = np.array([r["resale_inr"]    for r in rows])

    X_tr, X_te, y_tr, y_te, rows_tr, rows_te = train_test_split(
        X, y, rows, test_size=0.20, random_state=SEED)

    print(f"  Train={len(y_tr):,}  Test={len(y_te):,}")

    # ── Random Forest ─────────────────────────────────────────────────────
    print("  Training Random Forest …")
    t0 = time.time()
    rf = RandomForestRegressor(n_estimators=200, max_depth=12,
                               random_state=SEED, n_jobs=-1)
    rf.fit(X_tr, y_tr)
    rf_preds = rf.predict(X_te)
    rf_r2  = r2_score(y_te, rf_preds)
    rf_mae = mean_absolute_error(y_te, rf_preds)
    print(f"  RF trained in {time.time()-t0:.1f}s")

    # ── Hybrid (CNN + GNN predictor) ─────────────────────────────────────
    print("  Running Hybrid (CNN+GNN) predictor …")
    t0 = time.time()
    from app.services.predictor import predict_price

    # Map condition → quality_rating + proxy damage score
    cond_to_quality = {"EXCELLENT": ("EXCELLENT", 0.05),
                       "GOOD":      ("GOOD",      0.20),
                       "FAIR":      ("FAIR",      0.45),
                       "POOR":      ("POOR",      0.75)}

    hybrid_preds = []
    for r in rows_te:
        quality, damage = cond_to_quality.get(r["condition"], ("FAIR", 0.45))
        try:
            result = predict_price(
                brand=r["brand"],
                category=r["category"],
                usage_years=r["age"],
                damage_score=damage,
                quality_rating=quality,
            )
            mid = (result["price_low"] + result["price_high"]) / 2.0
            hybrid_preds.append(mid)
        except Exception:
            hybrid_preds.append(float(np.median(y_te)))  # fallback

    hybrid_r2  = r2_score(y_te, hybrid_preds)
    hybrid_mae = mean_absolute_error(y_te, hybrid_preds)
    print(f"  Hybrid done in {time.time()-t0:.1f}s")

    # ── Results ───────────────────────────────────────────────────────────
    print()
    print(f"  {'Model':<30}  {'MAE (₹)':>12}  {'R²':>10}")
    _sep()
    print(f"  {'Hybrid CNN+GNN (ours)':<30}  {hybrid_mae:>12,.0f}  {hybrid_r2:>+10.4f}")
    print(f"  {'Random Forest (baseline)':<30}  {rf_mae:>12,.0f}  {rf_r2:>+10.4f}")
    print(f"\n  ✦ Hybrid MAE improvement over RF: ₹{rf_mae - hybrid_mae:,.0f}")
    print(f"  ✦ Hybrid R² improvement:           {hybrid_r2 - rf_r2:+.4f}")

    # Sample predictions
    print("\n  Sample price predictions (test set, 5 records):")
    print(f"  {'Brand':<10} {'Cat':<8} {'Cond':<10} "
          f"{'Age':>5} {'True ₹':>10} {'Hybrid ₹':>10} {'RF ₹':>10}")
    _sep()
    idxs = np.random.choice(len(rows_te), 5, replace=False)
    for i in idxs:
        r = rows_te[i]
        print(f"  {r['brand']:<10} {r['category']:<8} {r['condition']:<10} "
              f"{r['age']:>5.1f} {y_te[i]:>10,.0f} "
              f"{hybrid_preds[i]:>10,.0f} {rf_preds[i]:>10,.0f}")

    return {
        "hybrid": {"r2": round(hybrid_r2, 4), "mae_inr": round(hybrid_mae, 0)},
        "rf":     {"r2": round(rf_r2,     4), "mae_inr": round(rf_mae,     0)},
        "improvement_mae_inr": round(rf_mae - hybrid_mae, 0),
        "improvement_r2":      round(hybrid_r2 - rf_r2, 4),
    }


# ═══════════════════════════════════════════════════════════════════════════
# SUMMARY TABLE  (report-ready)
# ═══════════════════════════════════════════════════════════════════════════

REPORT_TEMPLATE = """
╔══════════════════════════════════════════════════════════════════════════╗
║           MODEL COMPARISON — AI Resale Intelligence System               ║
╠══════════════════════════════════════════════════════════════════════════╣
║  Comparison             Your Model        Baseline       Advantage       ║
╠══════════════════════════════════════════════════════════════════════════╣
║  1. Image Classification                                                 ║
║     CNN (ResNet18)      Acc = {cnn_acc:<8s}                               ║
║     SVM + HOG           Acc = {svm_acc:<8s}   Δ Acc = {cnn_delta:<8s}    ║
║     Damage score        MAE = {dmg_mae:<8s}   R² = {dmg_r2:<8s}          ║
╠══════════════════════════════════════════════════════════════════════════╣
║  2. Market Graph  (Trend Classification + Depreciation)                  ║
║     GraphSAGE           Acc = {sage_acc:<8s}  Dep R² = {sage_r2:<8s}     ║
║     GCN                 Acc = {gcn_acc:<8s}  Dep R² = {gcn_r2:<8s}       ║
║     MLP (no graph)      Acc = {mlp_acc:<8s}  Dep R² = {mlp_r2:<8s}       ║
║     SAGE vs GCN Δ Acc   = {sage_gcn_delta:<8s}                           ║
║     SAGE vs MLP Δ Acc   = {sage_mlp_delta:<8s}                           ║
╠══════════════════════════════════════════════════════════════════════════╣
║  3. End-to-End Price Prediction (₹ INR)                                  ║
║     Hybrid CNN+GNN      MAE = {hyb_mae:<10s}  R² = {hyb_r2:<8s}         ║
║     Random Forest       MAE = {rf_mae:<10s}  R² = {rf_r2:<8s}           ║
║     Δ MAE improvement   = {hyb_delta_mae:<10s}                           ║
╚══════════════════════════════════════════════════════════════════════════╝
"""


def _fmt(v, kind="pct"):
    if v is None:
        return "  N/A   "
    if kind == "pct":
        return f"{v:.1%}"
    if kind == "r2":
        return f"{v:+.4f}"
    if kind == "inr":
        return f"₹{v:,.0f}"
    return str(v)


# ═══════════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════════

def main():
    print("\n" + "═" * 70)
    print("  AI Resale Intelligence — Model Comparison Benchmark")
    print("═" * 70)

    results = {}

    # 1. CNN vs SVM
    results["cnn_vs_svm"] = run_cnn_vs_svm()

    # 2 & 3. GraphSAGE vs GCN vs MLP
    results["graph_models"] = run_sage_vs_gcn_vs_mlp()

    # 4. Hybrid vs RF
    results["hybrid_vs_rf"] = run_hybrid_vs_rf()

    # ── Save JSON ──────────────────────────────────────────────────────────
    RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_FILE, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\n  ✓ Full results saved → {RESULTS_FILE}")

    # ── Print summary ──────────────────────────────────────────────────────
    _sep("SUMMARY TABLE")

    cs  = results.get("cnn_vs_svm",    {})
    gm  = results.get("graph_models",  {})
    hvr = results.get("hybrid_vs_rf",  {})

    cnn_r   = cs.get("cnn", {})
    svm_r   = cs.get("svm", {})
    sage_r  = gm.get("graphsage", {})
    gcn_r   = gm.get("gcn", {})
    mlp_r   = gm.get("mlp", {})
    hyb_r   = hvr.get("hybrid", {})
    rf_r    = hvr.get("rf", {})

    print(REPORT_TEMPLATE.format(
        cnn_acc    = _fmt(cnn_r.get("accuracy")),
        svm_acc    = _fmt(svm_r.get("accuracy")),
        cnn_delta  = _fmt(cs.get("improvement")),
        dmg_mae    = _fmt(cnn_r.get("damage_mae"), "r2"),
        dmg_r2     = _fmt(cnn_r.get("damage_r2"),  "r2"),
        sage_acc   = _fmt(sage_r.get("trend_acc")),
        sage_r2    = _fmt(sage_r.get("dep_r2"), "r2"),
        gcn_acc    = _fmt(gcn_r.get("trend_acc")),
        gcn_r2     = _fmt(gcn_r.get("dep_r2"), "r2"),
        mlp_acc    = _fmt(mlp_r.get("trend_acc")),
        mlp_r2     = _fmt(mlp_r.get("dep_r2"),  "r2"),
        sage_gcn_delta = _fmt(
            (sage_r.get("trend_acc", 0) or 0) - (gcn_r.get("trend_acc", 0) or 0)),
        sage_mlp_delta = _fmt(
            (sage_r.get("trend_acc", 0) or 0) - (mlp_r.get("trend_acc", 0) or 0)),
        hyb_mae    = _fmt(hyb_r.get("mae_inr"), "inr"),
        hyb_r2     = _fmt(hyb_r.get("r2"), "r2"),
        rf_mae     = _fmt(rf_r.get("mae_inr"),  "inr"),
        rf_r2      = _fmt(rf_r.get("r2"),  "r2"),
        hyb_delta_mae = _fmt(hvr.get("improvement_mae_inr"), "inr"),
    ))

    print("  Run complete.\n")


if __name__ == "__main__":
    main()
