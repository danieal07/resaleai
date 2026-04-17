package com.resale.auth.controller;

import com.resale.auth.dto.AuthResponse;
import com.resale.auth.dto.LoginRequest;
import com.resale.auth.dto.RegisterRequest;
import com.resale.auth.model.User;
import com.resale.auth.repository.UserRepository;
import com.resale.auth.security.JwtUtil;
import com.resale.auth.service.AuthService;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

@RestController
@RequestMapping("/api/auth")
public class AuthController {

    private final AuthService authService;
    private final JwtUtil jwtUtil;
    private final UserRepository userRepository;

    public AuthController(AuthService authService, JwtUtil jwtUtil, UserRepository userRepository) {
        this.authService = authService;
        this.jwtUtil = jwtUtil;
        this.userRepository = userRepository;
    }

    @PostMapping("/register")
    public ResponseEntity<AuthResponse> register(@Valid @RequestBody RegisterRequest request) {
        return ResponseEntity.ok(authService.register(request));
    }

    @PostMapping("/login")
    public ResponseEntity<AuthResponse> login(@Valid @RequestBody LoginRequest request) {
        return ResponseEntity.ok(authService.login(request));
    }

    /**
     * GET /api/auth/me — returns the currently authenticated user's profile.
     * Called by the React frontend on initial load to restore session from stored JWT.
     */
    @GetMapping("/me")
    public ResponseEntity<AuthResponse> me(HttpServletRequest request) {
        String auth = request.getHeader("Authorization");
        if (auth == null || !auth.startsWith("Bearer ")) {
            return ResponseEntity.status(401).build();
        }
        String token = auth.substring(7);
        if (!jwtUtil.isValid(token)) {
            return ResponseEntity.status(401).build();
        }
        var claims = jwtUtil.parseToken(token);
        Long userId = Long.parseLong(claims.getSubject());
        User user = userRepository.findById(userId).orElse(null);
        if (user == null) {
            return ResponseEntity.status(404).build();
        }
        // Return a token-less AuthResponse (token is already stored on the client)
        return ResponseEntity.ok(new AuthResponse(token, user.getEmail(), user.getName(), user.getRole(), user.getId()));
    }

    @GetMapping("/health")
    public ResponseEntity<Map<String, String>> health() {
        return ResponseEntity.ok(Map.of("status", "UP", "service", "auth-service"));
    }
}
