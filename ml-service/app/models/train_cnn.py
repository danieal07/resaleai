"""
CNN Training Script — Real Image Pipeline

Trains damage detection CNN on images from data/training/cnn/images/
Organized as: {EXCELLENT, GOOD, FAIR, POOR}/ folders.

Two-phase fine-tuning:
  Phase 1: Freeze backbone, train heads (10 epochs, LR=0.001)
  Phase 2: Unfreeze last ResNet blocks, fine-tune (20 epochs, LR=0.0001)

Target: 85-90%+ classification accuracy on quality grades.

Usage:
    cd ml-service
    source .venv/bin/activate
    python -m app.models.train_cnn
"""

import os
import sys
import csv
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, Dataset, random_split
from torchvision import transforms, datasets
from PIL import Image
import numpy as np
from pathlib import Path
from sklearn.metrics import classification_report, confusion_matrix

from app.models.cnn_model import DamageDetectionCNN, WEIGHTS_PATH, QUALITY_CLASSES

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
IMAGES_DIR = PROJECT_ROOT / "data" / "training" / "cnn" / "images"
METADATA_FILE = PROJECT_ROOT / "data" / "training" / "cnn" / "metadata.csv"

BATCH_SIZE = 32
PHASE1_EPOCHS = 10
PHASE2_EPOCHS = 20
PHASE1_LR = 0.001
PHASE2_LR = 0.0001


class DamageDataset(Dataset):
    """Custom dataset that loads images + regression labels from metadata."""

    def __init__(self, image_dir: Path, metadata_file: Path, transform=None):
        self.image_dir = image_dir
        self.transform = transform
        self.samples = []

        quality_to_idx = {q: i for i, q in enumerate(QUALITY_CLASSES)}

        # Load metadata
        if metadata_file.exists():
            with open(metadata_file) as f:
                reader = csv.DictReader(f)
                for row in reader:
                    img_path = image_dir / row["image_path"]
                    if img_path.exists():
                        self.samples.append({
                            "path": str(img_path),
                            "damage_score": float(row["damage_score"]),
                            "crack_severity": float(row["crack_severity"]) / 100.0,
                            "quality_idx": quality_to_idx.get(row["quality"], 2),
                        })

        if not self.samples:
            # Fallback: use ImageFolder structure
            for qi, quality in enumerate(QUALITY_CLASSES):
                qdir = image_dir / quality
                if qdir.exists():
                    for img_file in qdir.iterdir():
                        if img_file.suffix.lower() in (".jpg", ".jpeg", ".png"):
                            # Infer damage from class
                            damage = [0.1, 0.3, 0.5, 0.8][qi]
                            crack = [0.02, 0.1, 0.35, 0.7][qi]
                            self.samples.append({
                                "path": str(img_file),
                                "damage_score": damage + np.random.uniform(-0.05, 0.05),
                                "crack_severity": crack + np.random.uniform(-0.03, 0.03),
                                "quality_idx": qi,
                            })

        print(f"  Loaded {len(self.samples)} samples")

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        sample = self.samples[idx]
        image = Image.open(sample["path"]).convert("RGB")
        if self.transform:
            image = self.transform(image)

        damage = torch.tensor([sample["damage_score"]], dtype=torch.float32)
        crack = torch.tensor([sample["crack_severity"]], dtype=torch.float32)
        quality = torch.tensor(sample["quality_idx"], dtype=torch.long)

        return image, damage, crack, quality


# Augmentation transforms
train_transform = transforms.Compose([
    transforms.RandomResizedCrop(224, scale=(0.85, 1.0)),
    transforms.RandomHorizontalFlip(),
    transforms.RandomRotation(15),
    transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.1, hue=0.05),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])

val_transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])


def train():
    print("=" * 60)
    print("CNN Damage Detection Training")
    print("=" * 60)

    if not IMAGES_DIR.exists():
        print(f"ERROR: Training images not found at {IMAGES_DIR}")
        print("Run: python scripts/collect_all.py first")
        sys.exit(1)

    # Load full dataset
    print("\nLoading dataset...")
    full_dataset = DamageDataset(IMAGES_DIR, METADATA_FILE, transform=train_transform)

    if len(full_dataset) < 50:
        print(f"ERROR: Only {len(full_dataset)} images found. Need at least 50.")
        sys.exit(1)

    # Split: 70% train, 15% val, 15% test
    n = len(full_dataset)
    train_size = int(0.70 * n)
    val_size = int(0.15 * n)
    test_size = n - train_size - val_size

    train_set, val_set, test_set = random_split(
        full_dataset, [train_size, val_size, test_size],
        generator=torch.Generator().manual_seed(42)
    )

    # Override transform for val/test
    val_set.dataset.transform = val_transform

    train_loader = DataLoader(train_set, batch_size=BATCH_SIZE, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_set, batch_size=BATCH_SIZE, shuffle=False, num_workers=0)
    test_loader = DataLoader(test_set, batch_size=BATCH_SIZE, shuffle=False, num_workers=0)

    print(f"  Train: {train_size}, Val: {val_size}, Test: {test_size}")

    # Compute class weights for imbalanced data
    class_counts = [0] * 4
    for s in full_dataset.samples:
        class_counts[s["quality_idx"]] += 1
    total = sum(class_counts)
    class_weights = torch.FloatTensor([total / (4 * c) if c > 0 else 1.0 for c in class_counts])
    print(f"  Class distribution: {dict(zip(QUALITY_CLASSES, class_counts))}")
    print(f"  Class weights: {class_weights.tolist()}")

    # Initialize model
    model = DamageDetectionCNN()
    mse_loss = nn.MSELoss()
    ce_loss = nn.CrossEntropyLoss(weight=class_weights)

    # ========== Phase 1: Freeze backbone ==========
    print(f"\n--- Phase 1: Training heads only ({PHASE1_EPOCHS} epochs, LR={PHASE1_LR}) ---")
    for param in model.features.parameters():
        param.requires_grad = False

    optimizer = optim.Adam(
        filter(lambda p: p.requires_grad, model.parameters()),
        lr=PHASE1_LR, weight_decay=1e-4
    )

    best_val_acc = 0
    patience_counter = 0

    for epoch in range(PHASE1_EPOCHS):
        model.train()
        total_loss = 0
        correct = 0
        total = 0

        for images, damage, crack, quality in train_loader:
            dmg_pred, crack_pred, qual_pred = model(images)
            loss = mse_loss(dmg_pred, damage) + mse_loss(crack_pred, crack) + ce_loss(qual_pred, quality)

            optimizer.zero_grad()
            loss.backward()
            optimizer.step()

            total_loss += loss.item()
            correct += (qual_pred.argmax(dim=1) == quality).sum().item()
            total += quality.size(0)

        train_acc = correct / total
        val_acc = _evaluate_accuracy(model, val_loader)

        if (epoch + 1) % 2 == 0 or epoch == 0:
            print(f"  Epoch {epoch+1}/{PHASE1_EPOCHS} — Loss: {total_loss/len(train_loader):.4f}, "
                  f"Train Acc: {train_acc:.1%}, Val Acc: {val_acc:.1%}")

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            patience_counter = 0
        else:
            patience_counter += 1

    # ========== Phase 2: Fine-tune backbone ==========
    print(f"\n--- Phase 2: Fine-tuning backbone ({PHASE2_EPOCHS} epochs, LR={PHASE2_LR}) ---")

    # Unfreeze last 2 ResNet blocks (layer3 and layer4)
    for name, param in model.features.named_parameters():
        if "6" in name or "7" in name:  # layer3=6, layer4=7 in Sequential
            param.requires_grad = True

    optimizer = optim.Adam(
        filter(lambda p: p.requires_grad, model.parameters()),
        lr=PHASE2_LR, weight_decay=1e-4
    )
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, patience=3, factor=0.5)

    patience_counter = 0
    for epoch in range(PHASE2_EPOCHS):
        model.train()
        total_loss = 0
        correct = 0
        total = 0

        for images, damage, crack, quality in train_loader:
            dmg_pred, crack_pred, qual_pred = model(images)
            loss = mse_loss(dmg_pred, damage) + mse_loss(crack_pred, crack) + ce_loss(qual_pred, quality)

            optimizer.zero_grad()
            loss.backward()
            optimizer.step()

            total_loss += loss.item()
            correct += (qual_pred.argmax(dim=1) == quality).sum().item()
            total += quality.size(0)

        train_acc = correct / total
        val_acc = _evaluate_accuracy(model, val_loader)
        avg_loss = total_loss / len(train_loader)
        scheduler.step(avg_loss)

        if (epoch + 1) % 5 == 0 or epoch == 0:
            print(f"  Epoch {epoch+1}/{PHASE2_EPOCHS} — Loss: {avg_loss:.4f}, "
                  f"Train Acc: {train_acc:.1%}, Val Acc: {val_acc:.1%}")

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            patience_counter = 0
            # Save best model
            os.makedirs(os.path.dirname(WEIGHTS_PATH), exist_ok=True)
            torch.save(model.state_dict(), WEIGHTS_PATH)
        else:
            patience_counter += 1
            if patience_counter >= 5:
                print(f"  Early stopping at epoch {epoch+1}")
                break

    # ========== Final Evaluation on Test Set ==========
    print("\n--- Final Evaluation (Test Set) ---")
    # Load best model
    model.load_state_dict(torch.load(WEIGHTS_PATH, map_location="cpu", weights_only=True))
    model.eval()

    all_preds = []
    all_labels = []
    all_dmg_errors = []

    with torch.no_grad():
        for images, damage, crack, quality in test_loader:
            dmg_pred, crack_pred, qual_pred = model(images)
            preds = qual_pred.argmax(dim=1)
            all_preds.extend(preds.numpy())
            all_labels.extend(quality.numpy())
            all_dmg_errors.extend((dmg_pred - damage).abs().numpy().flatten())

    test_acc = sum(p == l for p, l in zip(all_preds, all_labels)) / len(all_labels)
    avg_dmg_mae = sum(all_dmg_errors) / len(all_dmg_errors)

    print(f"\n  Quality Classification Accuracy: {test_acc:.1%}")
    print(f"  Damage Score MAE: {avg_dmg_mae:.4f}")
    print(f"\n  Classification Report:")
    print(classification_report(all_labels, all_preds, target_names=QUALITY_CLASSES, digits=3))

    cm = confusion_matrix(all_labels, all_preds)
    print(f"  Confusion Matrix:")
    print(f"  {'':>12} " + " ".join(f"{q:>10}" for q in QUALITY_CLASSES))
    for i, row in enumerate(cm):
        print(f"  {QUALITY_CLASSES[i]:>12} " + " ".join(f"{v:>10}" for v in row))

    print(f"\n  Model saved to {WEIGHTS_PATH}")
    print(f"  Best validation accuracy: {best_val_acc:.1%}")

    return test_acc


def _evaluate_accuracy(model, loader):
    model.eval()
    correct = 0
    total = 0
    with torch.no_grad():
        for images, damage, crack, quality in loader:
            qual_pred = model(images)[2]
            correct += (qual_pred.argmax(dim=1) == quality).sum().item()
            total += quality.size(0)
    model.train()
    return correct / total if total > 0 else 0


if __name__ == "__main__":
    acc = train()
    if acc < 0.85:
        print(f"\nWARNING: Accuracy {acc:.1%} is below 85% target. Consider more training data.")
    else:
        print(f"\nTarget achieved: {acc:.1%} accuracy")
