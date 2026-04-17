package com.resale.product.dto;

import lombok.Data;

@Data
public class ProductUploadRequest {
    private String brand;
    private String model;
    private String category;
    private Double usageYears;
    private String condition;
    private String description;
}
