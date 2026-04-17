package com.resale.product.service;

import com.resale.product.model.Product;
import com.resale.product.model.ProductStatus;
import com.resale.product.repository.ProductRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.time.LocalDateTime;
import java.util.List;
import java.util.UUID;

@Service
@RequiredArgsConstructor
@Slf4j
public class ProductService {

    private final ProductRepository productRepository;

    @Value("${upload.path:./data/uploads}")
    private String uploadPath;

    public Product createProduct(String brand, String model, String category,
                                  Double usageYears, String condition, String description,
                                  MultipartFile image, Long sellerId) throws IOException {
        // Save image
        String imagePath = saveImage(image);

        Product product = new Product();
        product.setBrand(brand);
        product.setModel(model);
        product.setCategory(category);
        product.setUsageYears(usageYears != null ? usageYears : 0.0);
        product.setCondition(condition);
        product.setDescription(description);
        product.setImagePath(imagePath);
        product.setSellerId(sellerId);
        product.setStatus(ProductStatus.PENDING);

        return productRepository.save(product);
    }

    private String saveImage(MultipartFile image) throws IOException {
        Path uploadDir = Paths.get(uploadPath);
        Files.createDirectories(uploadDir);
        String fileName = UUID.randomUUID() + "_" + image.getOriginalFilename();
        Path filePath = uploadDir.resolve(fileName);
        Files.copy(image.getInputStream(), filePath);
        return "/uploads/" + fileName;
    }

    public List<Product> getApprovedProducts() {
        return productRepository.findByStatus(ProductStatus.APPROVED);
    }

    public List<Product> getProductsBySeller(Long sellerId) {
        return productRepository.findBySellerId(sellerId);
    }

    public List<Product> getPendingProducts() {
        return productRepository.findByStatus(ProductStatus.PENDING);
    }

    public List<Product> getAllProducts() {
        return productRepository.findAll();
    }

    public Product updateStatus(Long id, ProductStatus status) {
        Product product = productRepository.findById(id)
                .orElseThrow(() -> new RuntimeException("Product not found"));
        product.setStatus(status);
        product.setUpdatedAt(LocalDateTime.now());
        return productRepository.save(product);
    }

    public Product updatePriceAndScore(Long id, Double suggestedPrice, Double damageScore, String qualityRating) {
        Product product = productRepository.findById(id)
                .orElseThrow(() -> new RuntimeException("Product not found"));
        product.setSuggestedPrice(java.math.BigDecimal.valueOf(suggestedPrice));
        product.setDamageScore(damageScore);
        product.setQualityRating(qualityRating);
        product.setUpdatedAt(LocalDateTime.now());
        return productRepository.save(product);
    }

    public Product findById(Long id) {
        return productRepository.findById(id)
                .orElseThrow(() -> new RuntimeException("Product not found: " + id));
    }
}
