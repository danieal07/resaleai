"""
GNN Training Script — Real Market Data Pipeline

Trains GraphSAGE on market data from data/training/gnn/:
  - market_prices.csv (brand/model/condition/price records)
  - brand_specs.csv (computed brand-level features)
  - graph_edges.csv (brand-category-segment relationships)

Target: 85%+ trend classification accuracy, low MAE on depreciation.

Usage:
    cd ml-service
    source .venv/bin/activate
    python -m app.models.train_gnn
"""

import os
import sys
import csv
import torch
import torch.nn as nn
import torch.optim as optim
import torch.nn.functional as F
import numpy as np
from pathlib import Path

from app.models.gnn_model import MarketGraphSAGE, WEIGHTS_PATH, TREND_LABELS

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
GNN_DATA_DIR = PROJECT_ROOT / "data" / "training" / "gnn"

EPOCHS = 300
LR = 0.005
WEIGHT_DECAY = 1e-4


def load_data_from_csv():
    """Load graph data from CSV files."""
    prices_file = GNN_DATA_DIR / "market_prices.csv"
    specs_file = GNN_DATA_DIR / "brand_specs.csv"
    edges_file = GNN_DATA_DIR / "graph_edges.csv"

    if not all(f.exists() for f in [prices_file, specs_file, edges_file]):
        print("ERROR: GNN training data not found.")
        print("Run: python scripts/collect_all.py first")
        sys.exit(1)

    # Load brand specs
    brand_specs = {}
    with open(specs_file) as f:
        for row in csv.DictReader(f):
            brand_specs[row["brand"]] = {
                "avg_resale_ratio": float(row["avg_resale_ratio"]),
                "price_variance": float(row["price_variance"]),
                "avg_price": float(row["avg_price"]),
                "listing_volume": int(row["listing_volume"]),
                "model_count": int(row["model_count"]),
                "categories": row["categories"].split(","),
                "annual_depreciation": float(row["annual_depreciation"]),
            }

    # Load edges
    edges = []
    with open(edges_file) as f:
        for row in csv.DictReader(f):
            edges.append({
                "source": row["source"],
                "target": row["target"],
                "weight": float(row["weight"]),
                "edge_type": row["edge_type"],
            })

    # Load price data for ground truth computation
    price_data = []
    with open(prices_file) as f:
        for row in csv.DictReader(f):
            price_data.append(row)

    return brand_specs, edges, price_data


def build_graph_from_data(brand_specs, edges_data):
    """Build PyTorch tensors from CSV data."""
    # Collect all node names
    all_nodes = set()
    for e in edges_data:
        all_nodes.add(e["source"])
        all_nodes.add(e["target"])

    # Sort for deterministic ordering
    brands = sorted(b for b in all_nodes if b in brand_specs)
    categories = sorted(n for n in all_nodes if n in ("MOBILE", "LAPTOP"))
    segments = sorted(n for n in all_nodes if n in ("PREMIUM", "MID", "BUDGET"))
    other_nodes = sorted(all_nodes - set(brands) - set(categories) - set(segments))

    node_list = brands + categories + segments + other_nodes
    node_index = {name: i for i, name in enumerate(node_list)}
    n = len(node_list)

    # Feature dimension: 5
    feature_dim = 5
    features = np.zeros((n, feature_dim))

    # Brand features from real data
    for brand, spec in brand_specs.items():
        if brand in node_index:
            idx = node_index[brand]
            features[idx] = [
                spec["avg_resale_ratio"],
                1.0 - spec["price_variance"],  # Stability
                min(1.0, spec["listing_volume"] / 500),  # Normalized volume
                min(1.0, spec["model_count"] / 15),  # Normalized model diversity
                spec["annual_depreciation"],
            ]

    # Category features
    if "MOBILE" in node_index:
        features[node_index["MOBILE"]] = [0.55, 0.60, 0.70, 0.80, 0.20]
    if "LAPTOP" in node_index:
        features[node_index["LAPTOP"]] = [0.65, 0.70, 0.30, 0.40, 0.18]

    # Segment features
    if "PREMIUM" in node_index:
        features[node_index["PREMIUM"]] = [0.85, 0.80, 0.40, 0.30, 0.12]
    if "MID" in node_index:
        features[node_index["MID"]] = [0.55, 0.60, 0.60, 0.55, 0.20]
    if "BUDGET" in node_index:
        features[node_index["BUDGET"]] = [0.35, 0.40, 0.80, 0.75, 0.28]

    # Build adjacency matrix
    adj = np.eye(n)  # Self-loops
    for e in edges_data:
        if e["source"] in node_index and e["target"] in node_index:
            i, j = node_index[e["source"]], node_index[e["target"]]
            adj[i][j] = e["weight"]
            adj[j][i] = e["weight"]  # Undirected

    return (
        torch.FloatTensor(features),
        torch.FloatTensor(adj),
        node_index,
        brands,
    )


def compute_ground_truth(brand_specs, brands, node_index):
    """Compute training targets from real market data."""
    brand_indices = [node_index[b] for b in brands]

    depreciation = []
    trends = []
    price_factors = []

    for brand in brands:
        spec = brand_specs[brand]
        dep = spec["annual_depreciation"]
        depreciation.append([dep])

        # Trend: based on depreciation rate relative to market average
        if dep < 0.22:
            trends.append(2)  # UP (high retention = strong market)
        elif dep < 0.35:
            trends.append(1)  # STABLE
        else:
            trends.append(0)  # DOWN

        price_factors.append([spec["avg_resale_ratio"]])

    return (
        brand_indices,
        torch.FloatTensor(depreciation),
        torch.LongTensor(trends),
        torch.FloatTensor(price_factors),
    )


def train():
    print("=" * 60)
    print("GNN Market Intelligence Training (GraphSAGE)")
    print("=" * 60)

    # Load data
    print("\nLoading market data from CSV files...")
    brand_specs, edges_data, price_data = load_data_from_csv()
    print(f"  Brands: {len(brand_specs)}")
    print(f"  Edges: {len(edges_data)}")
    print(f"  Price records: {len(price_data)}")

    # Build graph
    print("\nBuilding graph...")
    features, adj, node_index, brands = build_graph_from_data(brand_specs, edges_data)
    print(f"  Nodes: {features.shape[0]}, Feature dim: {features.shape[1]}")

    # Ground truth
    brand_indices, gt_depreciation, gt_trend, gt_price = compute_ground_truth(
        brand_specs, brands, node_index
    )
    print(f"  Training brands: {len(brands)}")
    print(f"  Trend distribution: DOWN={sum(gt_trend == 0).item()}, "
          f"STABLE={sum(gt_trend == 1).item()}, UP={sum(gt_trend == 2).item()}")

    # Train/Val split (hold out 20% of brands)
    n_brands = len(brands)
    n_val = max(1, int(0.2 * n_brands))
    perm = torch.randperm(n_brands, generator=torch.Generator().manual_seed(42))
    train_mask = perm[n_val:]
    val_mask = perm[:n_val]

    # Initialize model
    model = MarketGraphSAGE(
        input_dim=features.shape[1],
        hidden_dim=64,
        output_dim=32,
    )

    mse_loss = nn.MSELoss()
    ce_loss = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    scheduler = optim.lr_scheduler.StepLR(optimizer, step_size=100, gamma=0.5)

    best_val_acc = 0
    print(f"\nTraining for {EPOCHS} epochs...")

    for epoch in range(EPOCHS):
        model.train()
        embeddings, depreciation, trend_logits, price_factor = model(features, adj)

        # Extract brand predictions
        brand_dep = depreciation[brand_indices]
        brand_trend = trend_logits[brand_indices]
        brand_price = price_factor[brand_indices]

        # Training loss (on train brands only)
        dep_loss = mse_loss(brand_dep[train_mask], gt_depreciation[train_mask])
        trend_loss = ce_loss(brand_trend[train_mask], gt_trend[train_mask])
        price_loss = mse_loss(brand_price[train_mask], gt_price[train_mask])

        # Graph smoothness loss
        neighbor_loss = torch.tensor(0.0)
        for i in range(adj.shape[0]):
            neighbors = (adj[i] > 0).nonzero(as_tuple=True)[0]
            if len(neighbors) > 1:
                node_emb = embeddings[i].unsqueeze(0)
                neighbor_embs = embeddings[neighbors]
                sim = F.cosine_similarity(node_emb, neighbor_embs)
                neighbor_loss = neighbor_loss + (1 - sim.mean())
        neighbor_loss = neighbor_loss / max(1, adj.shape[0])

        total_loss = dep_loss + trend_loss + price_loss + 0.1 * neighbor_loss

        optimizer.zero_grad()
        total_loss.backward()
        optimizer.step()
        scheduler.step()

        if (epoch + 1) % 50 == 0:
            model.eval()
            with torch.no_grad():
                _, dep_pred, trend_pred, price_pred = model(features, adj)

                # Train metrics
                train_trend_acc = (trend_pred[brand_indices][train_mask].argmax(dim=1) == gt_trend[train_mask]).float().mean()
                train_dep_mae = (dep_pred[brand_indices][train_mask] - gt_depreciation[train_mask]).abs().mean()

                # Val metrics
                val_trend_acc = (trend_pred[brand_indices][val_mask].argmax(dim=1) == gt_trend[val_mask]).float().mean()
                val_dep_mae = (dep_pred[brand_indices][val_mask] - gt_depreciation[val_mask]).abs().mean()

            print(f"  Epoch {epoch+1}/{EPOCHS} — Loss: {total_loss.item():.4f} | "
                  f"Train: trend_acc={train_trend_acc:.1%} dep_mae={train_dep_mae:.4f} | "
                  f"Val: trend_acc={val_trend_acc:.1%} dep_mae={val_dep_mae:.4f}")

            if val_trend_acc >= best_val_acc:
                best_val_acc = val_trend_acc
                os.makedirs(os.path.dirname(WEIGHTS_PATH), exist_ok=True)
                torch.save(model.state_dict(), WEIGHTS_PATH)

    # Save final if we never saved (small val set edge case)
    if best_val_acc == 0:
        os.makedirs(os.path.dirname(WEIGHTS_PATH), exist_ok=True)
        torch.save(model.state_dict(), WEIGHTS_PATH)

    # Final evaluation
    print("\n--- Final Evaluation ---")
    model.load_state_dict(torch.load(WEIGHTS_PATH, map_location="cpu", weights_only=True))
    model.eval()

    with torch.no_grad():
        _, dep_pred, trend_pred, price_pred = model(features, adj)

        # Overall accuracy
        all_trend_acc = (trend_pred[brand_indices].argmax(dim=1) == gt_trend).float().mean()
        all_dep_mae = (dep_pred[brand_indices] - gt_depreciation).abs().mean()
        all_price_mae = (price_pred[brand_indices] - gt_price).abs().mean()

    print(f"\n  Trend Classification Accuracy: {all_trend_acc:.1%}")
    print(f"  Depreciation MAE: {all_dep_mae:.4f}")
    print(f"  Price Factor MAE: {all_price_mae:.4f}")

    print(f"\n  Per-brand predictions:")
    print(f"  {'Brand':<20} {'Dep(pred)':>10} {'Dep(true)':>10} {'Trend(pred)':>12} {'Trend(true)':>12} {'PriceFact':>10}")
    with torch.no_grad():
        for i, brand in enumerate(brands):
            idx = node_index[brand]
            dep_p = dep_pred[idx].item()
            dep_t = gt_depreciation[i].item()
            trend_p = TREND_LABELS[trend_pred[idx].argmax().item()]
            trend_t = TREND_LABELS[gt_trend[i].item()]
            price_p = price_pred[idx].item()
            print(f"  {brand:<20} {dep_p:>10.3f} {dep_t:>10.3f} {trend_p:>12} {trend_t:>12} {price_p:>10.3f}")

    print(f"\n  Model saved to {WEIGHTS_PATH}")
    return all_trend_acc.item()


if __name__ == "__main__":
    acc = train()
    if acc < 0.85:
        print(f"\nWARNING: Trend accuracy {acc:.1%} is below 85% target.")
    else:
        print(f"\nTarget achieved: {acc:.1%} trend accuracy")
