package com.resale.product.controller;

import com.resale.product.model.Product;
import com.resale.product.model.ProductStatus;
import com.resale.product.security.JwtExtractor;
import com.resale.product.service.ProductService;
import jakarta.servlet.http.HttpServletRequest;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/products")
@RequiredArgsConstructor
public class ProductController {

    private final ProductService productService;
    private final JwtExtractor jwtExtractor;

    @GetMapping
    public ResponseEntity<List<Product>> getApprovedProducts() {
        return ResponseEntity.ok(productService.getApprovedProducts());
    }

    @GetMapping("/all")
    public ResponseEntity<List<Product>> getAllProducts(HttpServletRequest request) {
        String role = jwtExtractor.extractRole(request);
        if (!"ADMIN".equals(role)) {
            return ResponseEntity.status(403).build();
        }
        return ResponseEntity.ok(productService.getAllProducts());
    }

    @GetMapping("/pending")
    public ResponseEntity<List<Product>> getPendingProducts(HttpServletRequest request) {
        String role = jwtExtractor.extractRole(request);
        if (!"ADMIN".equals(role)) {
            return ResponseEntity.status(403).build();
        }
        return ResponseEntity.ok(productService.getPendingProducts());
    }

    @GetMapping("/my")
    public ResponseEntity<List<Product>> getMyProducts(HttpServletRequest request) {
        Long sellerId = jwtExtractor.extractUserId(request);
        return ResponseEntity.ok(productService.getProductsBySeller(sellerId));
    }

    @GetMapping("/{id}")
    public ResponseEntity<Product> getProduct(@PathVariable Long id) {
        return ResponseEntity.ok(productService.findById(id));
    }

    @PostMapping
    public ResponseEntity<Product> uploadProduct(
            @RequestParam("brand") String brand,
            @RequestParam("model") String model,
            @RequestParam("category") String category,
            @RequestParam(value = "usageYears", defaultValue = "0") Double usageYears,
            @RequestParam(value = "condition", defaultValue = "GOOD") String condition,
            @RequestParam(value = "description", required = false) String description,
            @RequestParam("image") MultipartFile image,
            HttpServletRequest request) throws IOException {

        Long sellerId = jwtExtractor.extractUserId(request);
        String role = jwtExtractor.extractRole(request);
        if (!"SELLER".equals(role) && !"ADMIN".equals(role)) {
            return ResponseEntity.status(403).build();
        }

        Product product = productService.createProduct(brand, model, category, usageYears,
                condition, description, image, sellerId);
        return ResponseEntity.ok(product);
    }

    @PutMapping("/{id}/status")
    public ResponseEntity<Product> updateStatus(
            @PathVariable Long id,
            @RequestBody Map<String, String> body,
            HttpServletRequest request) {
        String role = jwtExtractor.extractRole(request);
        if (!"ADMIN".equals(role)) {
            return ResponseEntity.status(403).build();
        }
        ProductStatus status = ProductStatus.valueOf(body.get("status").toUpperCase());
        return ResponseEntity.ok(productService.updateStatus(id, status));
    }

    @PutMapping("/{id}/price")
    public ResponseEntity<Product> updatePrice(
            @PathVariable Long id,
            @RequestBody Map<String, Object> body) {
        Double suggestedPrice = Double.parseDouble(body.get("suggestedPrice").toString());
        Double damageScore = body.containsKey("damageScore") ? Double.parseDouble(body.get("damageScore").toString()) : 0.5;
        String qualityRating = (String) body.getOrDefault("qualityRating", "FAIR");
        return ResponseEntity.ok(productService.updatePriceAndScore(id, suggestedPrice, damageScore, qualityRating));
    }

    @GetMapping("/health")
    public ResponseEntity<Map<String, String>> health() {
        return ResponseEntity.ok(Map.of("status", "UP", "service", "product-service"));
    }
}
