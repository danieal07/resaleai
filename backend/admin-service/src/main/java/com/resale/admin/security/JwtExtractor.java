package com.resale.admin.security;

import io.jsonwebtoken.Claims;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

import javax.crypto.SecretKey;
import java.nio.charset.StandardCharsets;

@Component
public class JwtExtractor {

    @Value("${jwt.secret}")
    private String secret;

    public Long extractUserId(HttpServletRequest request) {
        String header = request.getHeader("X-User-Id");
        if (header != null) return Long.parseLong(header);
        return Long.parseLong(extractClaims(request).getSubject());
    }

    public String extractRole(HttpServletRequest request) {
        String header = request.getHeader("X-User-Role");
        if (header != null) return header;
        return extractClaims(request).get("role", String.class);
    }

    private Claims extractClaims(HttpServletRequest request) {
        String auth = request.getHeader("Authorization");
        if (auth == null || !auth.startsWith("Bearer ")) throw new RuntimeException("No JWT");
        SecretKey key = Keys.hmacShaKeyFor(secret.getBytes(StandardCharsets.UTF_8));
        return Jwts.parser().verifyWith(key).build()
                .parseSignedClaims(auth.substring(7)).getPayload();
    }
}
