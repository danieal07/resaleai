package com.resale.pricing.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.AllArgsConstructor;
import lombok.Data;

@Data
@AllArgsConstructor
public class MlPredictRequest {
    private String brand;
    private String category;
    @JsonProperty("usage_years")
    private Double usageYears;
    @JsonProperty("damage_score")
    private Double damageScore;
    @JsonProperty("quality_rating")
    private String qualityRating;
}
