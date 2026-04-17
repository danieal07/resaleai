"""
CNN Model for Product Damage Detection

Architecture: ResNet18 backbone with multi-task heads
- Damage score regression (0-1)
- Crack severity regression (0-100%)
- Quality classification (EXCELLENT/GOOD/FAIR/POOR)

Uses transfer learning from ImageNet pre-trained weights.
"""

import torch
import torch.nn as nn
import torchvision.models as models
import torchvision.transforms as transforms
from PIL import Image
import io
import os
import logging

logger = logging.getLogger(__name__)

QUALITY_CLASSES = ["EXCELLENT", "GOOD", "FAIR", "POOR"]
WEIGHTS_PATH = os.path.join(os.path.dirname(__file__), "..", "weights", "cnn_damage.pt")


class DamageDetectionCNN(nn.Module):
    """Multi-task CNN for product damage assessment.

    Backbone: ResNet18 (pre-trained on ImageNet)
    Head 1: Damage score regression (sigmoid → 0-1)
    Head 2: Crack severity regression (sigmoid → 0-1, scaled to 0-100%)
    Head 3: Quality classification (4 classes)
    """

    def __init__(self):
        super().__init__()

        # ResNet18 backbone (remove final FC layer)
        backbone = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
        self.features = nn.Sequential(*list(backbone.children())[:-1])  # Output: 512-d
        self.feature_dim = 512

        # Shared representation layer
        self.shared = nn.Sequential(
            nn.Linear(self.feature_dim, 256),
            nn.ReLU(),
            nn.Dropout(0.3),
        )

        # Task-specific heads
        self.damage_head = nn.Sequential(
            nn.Linear(256, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid(),  # Output: 0-1
        )

        self.crack_head = nn.Sequential(
            nn.Linear(256, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid(),  # Output: 0-1 (multiply by 100 for %)
        )

        self.quality_head = nn.Sequential(
            nn.Linear(256, 64),
            nn.ReLU(),
            nn.Linear(64, len(QUALITY_CLASSES)),  # 4-class classification
        )

    def forward(self, x):
        # Extract features
        features = self.features(x)
        features = features.view(features.size(0), -1)  # Flatten

        # Shared layer
        shared = self.shared(features)

        # Task outputs
        damage_score = self.damage_head(shared)
        crack_severity = self.crack_head(shared)
        quality_logits = self.quality_head(shared)

        return damage_score, crack_severity, quality_logits


# Image preprocessing pipeline (matches ImageNet normalization)
preprocess = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])


def load_cnn_model() -> DamageDetectionCNN:
    """Load CNN model with weights if available, otherwise use initialized model."""
    model = DamageDetectionCNN()
    model.eval()

    if os.path.exists(WEIGHTS_PATH):
        try:
            state = torch.load(WEIGHTS_PATH, map_location="cpu", weights_only=True)
            model.load_state_dict(state)
            logger.info(f"Loaded CNN weights from {WEIGHTS_PATH}")
        except Exception as e:
            logger.warning(f"Could not load CNN weights: {e}. Using initialized model.")
    else:
        logger.info("No CNN weights found. Using ImageNet-initialized model (run train_cnn.py to train).")

    return model


def predict_damage(model: DamageDetectionCNN, image_bytes: bytes) -> dict:
    """Run CNN inference on a single image."""
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    input_tensor = preprocess(image).unsqueeze(0)

    with torch.no_grad():
        damage_score, crack_severity, quality_logits = model(input_tensor)

    damage = damage_score.item()
    crack = crack_severity.item() * 100  # Convert to percentage
    quality_idx = quality_logits.argmax(dim=1).item()
    quality = QUALITY_CLASSES[quality_idx]

    return {
        "damage_score": round(damage, 3),
        "crack_severity": round(crack, 1),
        "quality_rating": quality,
    }
