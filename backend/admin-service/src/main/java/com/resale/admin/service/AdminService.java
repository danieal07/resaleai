package com.resale.admin.service;

import com.resale.admin.model.AuditLog;
import com.resale.admin.repository.AuditLogRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;

import java.util.List;
import java.util.Map;

@Service
@RequiredArgsConstructor
@Slf4j
public class AdminService {

    private final AuditLogRepository auditLogRepository;
    private final RestTemplate restTemplate;

    @Value("${product.service.url:http://localhost:8082}")
    private String productServiceUrl;

    /**
     * Internal service-to-service headers.
     * The product-service JwtExtractor already supports X-User-Role / X-User-Id headers
     * as a bypass for internal calls — no JWT needed for intra-service traffic.
     */
    private HttpHeaders internalHeaders() {
        HttpHeaders headers = new HttpHeaders();
        headers.set("X-User-Role", "ADMIN");
        headers.set("X-User-Id",   "0");          // system admin id for internal calls
        headers.setContentType(MediaType.APPLICATION_JSON);
        return headers;
    }

    public List<Map<String, Object>> getAllProducts() {
        try {
            return restTemplate.exchange(
                    productServiceUrl + "/api/products/all",
                    HttpMethod.GET,
                    new HttpEntity<>(internalHeaders()),
                    new ParameterizedTypeReference<List<Map<String, Object>>>() {}
            ).getBody();
        } catch (Exception e) {
            log.error("Failed to fetch products: {}", e.getMessage());
            return List.of();
        }
    }

    public List<Map<String, Object>> getPendingProducts() {
        try {
            return restTemplate.exchange(
                    productServiceUrl + "/api/products/pending",
                    HttpMethod.GET,
                    new HttpEntity<>(internalHeaders()),
                    new ParameterizedTypeReference<List<Map<String, Object>>>() {}
            ).getBody();
        } catch (Exception e) {
            log.error("Failed to fetch pending products: {}", e.getMessage());
            return List.of();
        }
    }

    public void approveProduct(Long productId, Long adminId) {
        try {
            HttpEntity<Map<String, String>> entity =
                    new HttpEntity<>(Map.of("status", "APPROVED"), internalHeaders());
            restTemplate.exchange(
                    productServiceUrl + "/api/products/" + productId + "/status",
                    HttpMethod.PUT,
                    entity,
                    Void.class
            );
            logAction(adminId, "APPROVE_PRODUCT", "PRODUCT", productId, "Product approved");
        } catch (Exception e) {
            throw new RuntimeException("Failed to approve product: " + e.getMessage());
        }
    }

    public void rejectProduct(Long productId, Long adminId, String reason) {
        try {
            HttpEntity<Map<String, String>> entity =
                    new HttpEntity<>(Map.of("status", "REJECTED"), internalHeaders());
            restTemplate.exchange(
                    productServiceUrl + "/api/products/" + productId + "/status",
                    HttpMethod.PUT,
                    entity,
                    Void.class
            );
            logAction(adminId, "REJECT_PRODUCT", "PRODUCT", productId, "Rejected: " + reason);
        } catch (Exception e) {
            throw new RuntimeException("Failed to reject product: " + e.getMessage());
        }
    }

    public List<AuditLog> getRecentLogs() {
        return auditLogRepository.findTop50ByOrderByCreatedAtDesc();
    }

    private void logAction(Long adminId, String action, String targetType, Long targetId, String details) {
        AuditLog log = new AuditLog();
        log.setAdminId(adminId);
        log.setAction(action);
        log.setTargetType(targetType);
        log.setTargetId(targetId);
        log.setDetails(details);
        auditLogRepository.save(log);
    }
}
