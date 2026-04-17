package com.resale.pricing.dto;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.Data;

/**
 * Response from the ML service /predict endpoint.
 *
 * ML service returns:
 *   price_low, price_high, confidence, market_trend, gnn_insights
 *
 * We use priceLow+priceHigh average as the predicted price,
 * and fill damage/quality from the original request parameters.
 */
@Data
@JsonIgnoreProperties(ignoreUnknown = true)
public class MlPredictResponse {

    @JsonProperty("price_low")
    private Double priceLow;

    @JsonProperty("price_high")
    private Double priceHigh;

    /** Confidence score (0–1). ML service field name is "confidence". */
    private Double confidence;

    @JsonProperty("market_trend")
    private String marketTrend;

    /** Returns the mid-point price (average of low and high). */
    public double getPredictedPrice() {
        double low  = priceLow  != null ? priceLow  : 0.0;
        double high = priceHigh != null ? priceHigh : 0.0;
        return (low + high) / 2.0;
    }
}
