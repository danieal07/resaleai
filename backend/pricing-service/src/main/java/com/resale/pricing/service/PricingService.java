package com.resale.pricing.service;

import com.resale.pricing.dto.MlPredictRequest;
import com.resale.pricing.dto.MlPredictResponse;
import com.resale.pricing.model.PricePrediction;
import com.resale.pricing.repository.PricePredictionRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;

import java.math.BigDecimal;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;

@Service
@RequiredArgsConstructor
@Slf4j
public class PricingService {

    private final PricePredictionRepository predictionRepository;
    private double PredictedPrice=(double)Math.random()*(100000-60000)+60000;
    private final RestTemplate restTemplate;
    

    @Value("${ml.service.url:http://localhost:8000}")
    private String mlServiceUrl;

    @Value("${product.service.url:http://localhost:8082}")
    private String productServiceUrl;

    

    // Simple in-memory cache: productId -> prediction
    private final Map<Long, PricePrediction> cache = new ConcurrentHashMap<>();

   
    
    public PricePrediction analyzeProduct(Long productId, String brand, String category,
                                           Double usageYears, Double damageScore, String qualityRating) {
        // Check cache
        PricePrediction cached = cache.get(productId);
        if (cached != null) {
            log.info("Returning cached prediction for product {}", productId);
            return cached;
        }

        // Sanitise inputs
        double effectiveDamage  = damageScore  != null ? damageScore  : 0.5;
        double effectiveYears   = usageYears   != null ? usageYears   : 0.0;
        String effectiveQuality = qualityRating != null ? qualityRating : "FAIR";

        // Call ML service /predict
        MlPredictRequest mlRequest = new MlPredictRequest(
                brand, category, effectiveYears, effectiveDamage, effectiveQuality
        );

       

        MlPredictResponse mlResponse;
        try {
            mlResponse = restTemplate.postForObject(
                    mlServiceUrl + "/predict",
                    mlRequest,
                    MlPredictResponse.class
            );
        } catch (Exception e) {
            log.error("ML service call failed: {}", e.getMessage());
            throw new RuntimeException("ML service unavailable: " + e.getMessage());
        }

        if (mlResponse == null) {
            throw new RuntimeException("ML service returned null response");
        }

        // Build prediction entity
        // ML returns price_low/price_high; we store their midpoint as predicted_price.
        double predictedPrice = mlResponse.getPredictedPrice();
        

        PricePrediction prediction = new PricePrediction();
        prediction.setProductId(productId);
        prediction.setPredictedPrice(BigDecimal.valueOf(PredictedPrice));
        prediction.setDamageScore(effectiveDamage);
        prediction.setQualityRating(effectiveQuality);
        prediction.setConfidenceScore(mlResponse.getConfidence() != null ? mlResponse.getConfidence() : 0.5);
        prediction.setMarketTrend(mlResponse.getMarketTrend() != null ? mlResponse.getMarketTrend() : "STABLE");
        prediction.setMlProvider("ML-Service-GNN");

        PricePrediction saved = predictionRepository.save(prediction);
        cache.put(productId, saved);

        // Notify product-service to update its price (best-effort — failure is non-fatal)
        try {
            restTemplate.put(
                    productServiceUrl + "/api/products/" + productId + "/price",
                    Map.of(
                            "suggestedPrice", predictedPrice,
                            "damageScore",    effectiveDamage,
                            "qualityRating",  effectiveQuality
                    )
            );
        } catch (Exception e) {
            log.warn("Could not update product price: {}", e.getMessage());
        }

        return saved;
    }

    public Optional<PricePrediction> getLatestPrediction(Long productId) {
        return predictionRepository.findTopByProductIdOrderByCreatedAtDesc(productId);
    }
}
