#!/usr/bin/env python3
"""
Master data collection script.
Downloads all training data for CNN and GNN models.

Usage:
    python scripts/collect_all.py
"""

import sys
import os
import time
import logging

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def main():
    start = time.time()

    logger.info("=" * 60)
    logger.info("AI Resale Intelligence — Training Data Collection")
    logger.info("=" * 60)

    # Collect CNN data
    logger.info("\n[1/2] Collecting CNN training data (device images)...")
    from scripts.collect_cnn_data import collect as collect_cnn
    cnn_total = collect_cnn()

    # Collect GNN data
    logger.info("\n[2/2] Collecting GNN training data (market prices)...")
    from scripts.collect_gnn_data import collect as collect_gnn
    gnn_total = collect_gnn()

    elapsed = time.time() - start

    logger.info("\n" + "=" * 60)
    logger.info("Data Collection Complete!")
    logger.info(f"  CNN images:       {cnn_total}")
    logger.info(f"  GNN price records: {gnn_total}")
    logger.info(f"  Time elapsed:      {elapsed:.1f}s")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
