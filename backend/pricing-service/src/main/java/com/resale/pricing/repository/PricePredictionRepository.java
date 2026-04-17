package com.resale.pricing.repository;

import com.resale.pricing.model.PricePrediction;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.Optional;

public interface PricePredictionRepository extends JpaRepository<PricePrediction, Long> {
    Optional<PricePrediction> findTopByProductIdOrderByCreatedAtDesc(Long productId);
    List<PricePrediction> findByProductId(Long productId);
}
