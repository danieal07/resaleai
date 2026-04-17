package com.resale.pricing.model;

import jakarta.persistence.*;
import lombok.Data;
import lombok.NoArgsConstructor;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Entity
@Table(name = "price_predictions")
@Data
@NoArgsConstructor
public class PricePrediction {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "product_id")
    private Long productId;

    @Column(name = "predicted_price", precision = 10, scale = 2)
    private BigDecimal predictedPrice;

    @Column(name = "damage_score")
    private Double damageScore;

    @Column(name = "quality_rating")
    private String qualityRating;

    @Column(name = "confidence_score")
    private Double confidenceScore;

    @Column(name = "market_trend")
    private String marketTrend;

    @Column(name = "ml_provider")
    private String mlProvider;

    @Column(name = "created_at")
    private LocalDateTime createdAt = LocalDateTime.now();
}
