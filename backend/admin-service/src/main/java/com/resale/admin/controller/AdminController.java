package com.resale.admin.controller;

import com.resale.admin.model.AuditLog;
import com.resale.admin.security.JwtExtractor;
import com.resale.admin.service.AdminService;
import jakarta.servlet.http.HttpServletRequest;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/admin")
@RequiredArgsConstructor
public class AdminController {

    private final AdminService adminService;
    private final JwtExtractor jwtExtractor;

    private void requireAdmin(HttpServletRequest request) {
        String role = jwtExtractor.extractRole(request);
        if (!"ADMIN".equals(role)) {
            throw new RuntimeException("Access denied");
        }
    }

    @GetMapping("/products")
    public ResponseEntity<List<Map<String, Object>>> getAllProducts(HttpServletRequest request) {
        requireAdmin(request);
        return ResponseEntity.ok(adminService.getAllProducts());
    }

    @GetMapping("/products/pending")
    public ResponseEntity<List<Map<String, Object>>> getPendingProducts(HttpServletRequest request) {
        requireAdmin(request);
        return ResponseEntity.ok(adminService.getPendingProducts());
    }

    @PutMapping("/products/{id}/approve")
    public ResponseEntity<Map<String, String>> approveProduct(
            @PathVariable Long id,
            HttpServletRequest request) {
        requireAdmin(request);
        Long adminId = jwtExtractor.extractUserId(request);
        adminService.approveProduct(id, adminId);
        return ResponseEntity.ok(Map.of("message", "Product approved", "productId", String.valueOf(id)));
    }

    @PutMapping("/products/{id}/reject")
    public ResponseEntity<Map<String, String>> rejectProduct(
            @PathVariable Long id,
            @RequestBody(required = false) Map<String, String> body,
            HttpServletRequest request) {
        requireAdmin(request);
        Long adminId = jwtExtractor.extractUserId(request);
        String reason = body != null ? body.getOrDefault("reason", "No reason provided") : "No reason provided";
        adminService.rejectProduct(id, adminId, reason);
        return ResponseEntity.ok(Map.of("message", "Product rejected", "productId", String.valueOf(id)));
    }

    @GetMapping("/logs")
    public ResponseEntity<List<AuditLog>> getAuditLogs(HttpServletRequest request) {
        requireAdmin(request);
        return ResponseEntity.ok(adminService.getRecentLogs());
    }

    @GetMapping("/stats")
    public ResponseEntity<Map<String, Object>> getStats(HttpServletRequest request) {
        requireAdmin(request);
        List<Map<String, Object>> pending = adminService.getPendingProducts();
        List<Map<String, Object>> all = adminService.getAllProducts();
        return ResponseEntity.ok(Map.of(
                "totalProducts", all.size(),
                "pendingReview", pending.size(),
                "service", "admin-service"
        ));
    }

    @GetMapping("/health")
    public ResponseEntity<Map<String, String>> health() {
        return ResponseEntity.ok(Map.of("status", "UP", "service", "admin-service"));
    }
}
