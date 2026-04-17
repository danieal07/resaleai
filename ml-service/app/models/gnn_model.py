"""
GNN (GraphSAGE) for Market Intelligence

Captures relationships:
  - Product ↔ Brand (brand reputation, depreciation patterns)
  - Product ↔ Category (mobile vs laptop market dynamics)
  - Brand ↔ Market (demand trends, price stability)

Uses GraphSAGE (Hamilton et al., 2017) implemented in pure PyTorch.
No torch_geometric dependency — keeps installation simple.

Outputs:
  - Brand depreciation factor
  - Market trend (UP/DOWN/STABLE)
  - Price adjustment multiplier based on market position
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
import os
import json
import logging

logger = logging.getLogger(__name__)

WEIGHTS_PATH = os.path.join(os.path.dirname(__file__), "..", "weights", "gnn_market.pt")
GRAPH_DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "weights", "market_graph.json")


# ============================================================
# GraphSAGE Layers (pure PyTorch implementation)
# ============================================================

class SAGEConv(nn.Module):
    """Single GraphSAGE convolution layer.

    Aggregates neighbor features via mean pooling,
    concatenates with self features, and transforms.
    """

    def __init__(self, in_features: int, out_features: int):
        super().__init__()
        # W for combining self + aggregated neighbor features
        self.linear = nn.Linear(in_features * 2, out_features)

    def forward(self, x: torch.Tensor, adj: torch.Tensor) -> torch.Tensor:
        """
        x:   (N, in_features) node feature matrix
        adj: (N, N) adjacency matrix (can be weighted)
        """
        # Normalize adjacency for mean aggregation
        degree = adj.sum(dim=1, keepdim=True).clamp(min=1)
        adj_norm = adj / degree

        # Aggregate neighbor features (mean pooling)
        neighbor_agg = torch.mm(adj_norm, x)

        # Concatenate self + neighbor
        combined = torch.cat([x, neighbor_agg], dim=1)

        # Transform
        out = self.linear(combined)
        out = F.normalize(out, p=2, dim=1)  # L2 normalize embeddings
        return out


class MarketGraphSAGE(nn.Module):
    """2-layer GraphSAGE for market intelligence.

    Node types in the graph:
      - Brand nodes (Apple, Samsung, Dell, etc.)
      - Category nodes (MOBILE, LAPTOP)
      - Market segment nodes (PREMIUM, MID, BUDGET)

    Edge types:
      - Brand → Category (which categories a brand operates in)
      - Brand → Segment (brand's market positioning)
      - Category → Segment (category price distribution)

    All represented in a unified adjacency matrix with
    initial node features encoding brand/category/segment properties.
    """

    def __init__(self, input_dim: int, hidden_dim: int = 64, output_dim: int = 32):
        super().__init__()
        self.sage1 = SAGEConv(input_dim, hidden_dim)
        self.sage2 = SAGEConv(hidden_dim, output_dim)

        # Prediction heads from node embeddings
        self.depreciation_head = nn.Linear(output_dim, 1)      # Depreciation rate
        self.trend_head = nn.Linear(output_dim, 3)              # UP/DOWN/STABLE
        self.price_factor_head = nn.Linear(output_dim, 1)       # Price adjustment

    def forward(self, x: torch.Tensor, adj: torch.Tensor):
        # Two-layer GraphSAGE
        h = F.relu(self.sage1(x, adj))
        h = self.sage2(h, adj)

        # Per-node predictions
        depreciation = torch.sigmoid(self.depreciation_head(h))    # 0-1
        trend_logits = self.trend_head(h)                          # 3-class
        price_factor = torch.sigmoid(self.price_factor_head(h))    # 0-1

        return h, depreciation, trend_logits, price_factor


# ============================================================
# Market Knowledge Graph
# ============================================================

# Node definitions for the market graph
BRANDS = [
    "apple", "samsung", "google", "oneplus", "xiaomi",
    "dell", "hp", "lenovo", "asus", "acer",
]
CATEGORIES = ["MOBILE", "LAPTOP"]
SEGMENTS = ["PREMIUM", "MID", "BUDGET"]

# Brand → category mapping
BRAND_CATEGORIES = {
    "apple": ["MOBILE", "LAPTOP"], "samsung": ["MOBILE", "LAPTOP"],
    "google": ["MOBILE"], "oneplus": ["MOBILE"], "xiaomi": ["MOBILE"],
    "dell": ["LAPTOP"], "hp": ["LAPTOP"], "lenovo": ["LAPTOP"],
    "asus": ["LAPTOP"], "acer": ["LAPTOP"],
}

# Brand → market segment
BRAND_SEGMENTS = {
    "apple": "PREMIUM", "samsung": "PREMIUM", "google": "MID",
    "oneplus": "MID", "xiaomi": "BUDGET",
    "dell": "MID", "hp": "MID", "lenovo": "MID",
    "asus": "MID", "acer": "BUDGET",
}

# Initial node features
BRAND_FEATURES = {
    # [avg_price_retention, brand_strength, market_share, innovation_score, years_in_market/10]
    "apple":   [0.85, 0.95, 0.28, 0.90, 4.7],
    "samsung": [0.70, 0.88, 0.22, 0.85, 5.5],
    "google":  [0.65, 0.75, 0.05, 0.80, 0.9],
    "oneplus": [0.60, 0.60, 0.03, 0.70, 1.1],
    "xiaomi":  [0.50, 0.55, 0.14, 0.65, 1.4],
    "dell":    [0.60, 0.70, 0.17, 0.60, 4.0],
    "hp":      [0.55, 0.65, 0.22, 0.55, 8.5],
    "lenovo":  [0.58, 0.68, 0.25, 0.60, 4.0],
    "asus":    [0.55, 0.60, 0.08, 0.65, 3.5],
    "acer":    [0.45, 0.50, 0.07, 0.50, 4.5],
}


def build_market_graph() -> tuple:
    """Build the market knowledge graph.

    Returns:
        node_features: (N, feature_dim) tensor
        adjacency: (N, N) tensor
        node_index: dict mapping node names to indices
    """
    all_nodes = BRANDS + CATEGORIES + SEGMENTS
    node_index = {name: i for i, name in enumerate(all_nodes)}
    n = len(all_nodes)
    feature_dim = 5

    # Initialize node features
    features = np.zeros((n, feature_dim))

    # Brand features
    for brand, feat in BRAND_FEATURES.items():
        features[node_index[brand]] = feat

    # Category features: [avg_price, volatility, growth_rate, device_count_norm, replacement_cycle]
    features[node_index["MOBILE"]] = [0.55, 0.40, 0.05, 0.70, 0.25]
    features[node_index["LAPTOP"]] = [0.65, 0.30, 0.03, 0.30, 0.40]

    # Segment features: [price_tier, stability, demand, elasticity, margin]
    features[node_index["PREMIUM"]] = [0.90, 0.85, 0.60, 0.30, 0.80]
    features[node_index["MID"]]     = [0.55, 0.65, 0.75, 0.55, 0.50]
    features[node_index["BUDGET"]]  = [0.25, 0.45, 0.85, 0.80, 0.25]

    # Build adjacency matrix
    adj = np.zeros((n, n))

    for brand, cats in BRAND_CATEGORIES.items():
        for cat in cats:
            bi, ci = node_index[brand], node_index[cat]
            adj[bi][ci] = 1.0
            adj[ci][bi] = 1.0  # Undirected

    for brand, seg in BRAND_SEGMENTS.items():
        bi, si = node_index[brand], node_index[seg]
        adj[bi][si] = 1.0
        adj[si][bi] = 1.0

    # Category → segment edges
    for cat in CATEGORIES:
        for seg in SEGMENTS:
            ci, si = node_index[cat], node_index[seg]
            adj[ci][si] = 0.5  # Weaker connection
            adj[si][ci] = 0.5

    # Self-loops
    np.fill_diagonal(adj, 1.0)

    return (
        torch.FloatTensor(features),
        torch.FloatTensor(adj),
        node_index,
    )


TREND_LABELS = ["DOWN", "STABLE", "UP"]


def load_gnn_model() -> tuple:
    """Load GNN model and market graph data."""
    features, adj, node_index = build_market_graph()
    feature_dim = features.shape[1]

    model = MarketGraphSAGE(input_dim=feature_dim, hidden_dim=64, output_dim=32)
    model.eval()

    if os.path.exists(WEIGHTS_PATH):
        try:
            state = torch.load(WEIGHTS_PATH, map_location="cpu", weights_only=True)
            model.load_state_dict(state)
            logger.info(f"Loaded GNN weights from {WEIGHTS_PATH}")
        except Exception as e:
            logger.warning(f"Could not load GNN weights: {e}. Using initialized model.")
    else:
        logger.info("No GNN weights found. Using initialized model (run train_gnn.py to train).")

    return model, features, adj, node_index


def predict_market(model: MarketGraphSAGE, features: torch.Tensor,
                   adj: torch.Tensor, node_index: dict,
                   brand: str, category: str) -> dict:
    """Get market intelligence for a brand+category pair."""
    brand_lower = brand.lower()
    category_upper = category.upper()

    # Fallback for unknown brands
    if brand_lower not in node_index:
        brand_lower = "xiaomi"  # Default to budget brand

    brand_idx = node_index[brand_lower]
    cat_idx = node_index.get(category_upper, node_index["MOBILE"])

    with torch.no_grad():
        embeddings, depreciation, trend_logits, price_factor = model(features, adj)

    # Extract predictions for this brand
    brand_depreciation = depreciation[brand_idx].item()
    brand_trend_idx = trend_logits[brand_idx].argmax().item()
    brand_price_factor = price_factor[brand_idx].item()

    # Also consider category influence
    cat_trend_idx = trend_logits[cat_idx].argmax().item()
    cat_price_factor = price_factor[cat_idx].item()

    # Blend brand and category signals
    final_trend_idx = brand_trend_idx if brand_trend_idx == cat_trend_idx else 1  # Default STABLE on conflict
    final_price_factor = 0.7 * brand_price_factor + 0.3 * cat_price_factor

    # Brand similarity: cosine similarity between brand embedding and all other brands
    brand_emb = embeddings[brand_idx].unsqueeze(0)
    brand_indices = [node_index[b] for b in BRANDS if b != brand_lower]
    other_embs = embeddings[brand_indices]
    similarities = F.cosine_similarity(brand_emb, other_embs)
    most_similar_idx = similarities.argmax().item()
    similar_brands = [b for b in BRANDS if b != brand_lower]

    return {
        "depreciation_rate": round(brand_depreciation, 3),
        "market_trend": TREND_LABELS[final_trend_idx],
        "price_adjustment_factor": round(final_price_factor, 3),
        "brand_strength": round(BRAND_FEATURES.get(brand_lower, [0.5])[1] if brand_lower in BRAND_FEATURES else 0.5, 2),
        "similar_brand": similar_brands[most_similar_idx] if similar_brands else brand_lower,
        "market_segment": BRAND_SEGMENTS.get(brand_lower, "MID"),
    }
