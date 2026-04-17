package com.resale.pricing.controller;

import com.resale.pricing.model.PricePrediction;
import com.resale.pricing.service.PricingService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

@RestController
@RequestMapping("/api/pricing")
@RequiredArgsConstructor
public class PricingController {

    private final PricingService pricingService;

    @PostMapping("/{productId}/analyze")
    public ResponseEntity<PricePrediction> analyze(
            @PathVariable Long productId,
            @RequestBody Map<String, Object> body) {

        String brand = (String) body.getOrDefault("brand", "Unknown");
        String category = (String) body.getOrDefault("category", "mobile");
        Double usageYears = body.containsKey("usageYears") ? Double.parseDouble(body.get("usageYears").toString()) : 0.0;
        Double damageScore = body.containsKey("damageScore") ? Double.parseDouble(body.get("damageScore").toString()) : 0.5;
        String qualityRating = (String) body.getOrDefault("qualityRating", "FAIR");

        PricePrediction prediction = pricingService.analyzeProduct(
                productId, brand, category, usageYears, damageScore, qualityRating);
        return ResponseEntity.ok(prediction);
    }

    @GetMapping("/{productId}/latest")
    public ResponseEntity<PricePrediction> getLatest(@PathVariable Long productId) {
        return pricingService.getLatestPrediction(productId)
                .map(ResponseEntity::ok)
                .orElse(ResponseEntity.notFound().build());
    }

    @GetMapping("/health")
    public ResponseEntity<Map<String, String>> health() {
        return ResponseEntity.ok(Map.of("status", "UP", "service", "pricing-service"));
    }
}
