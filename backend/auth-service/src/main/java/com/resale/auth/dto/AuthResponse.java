package com.resale.auth.dto;

import com.resale.auth.model.Role;

public class AuthResponse {
    private String token;
    private String email;
    private String name;
    private Role role;
    private Long userId;

    public AuthResponse() {}

    public AuthResponse(String token, String email, String name, Role role, Long userId) {
        this.token = token;
        this.email = email;
        this.name = name;
        this.role = role;
        this.userId = userId;
    }

    public String getToken() { return token; }
    public void setToken(String token) { this.token = token; }

    public String getEmail() { return email; }
    public void setEmail(String email) { this.email = email; }

    public String getName() { return name; }
    public void setName(String name) { this.name = name; }

    /** Alias for name — used by the React frontend which expects 'fullName' */
    public String getFullName() { return name; }

    public Role getRole() { return role; }
    public void setRole(Role role) { this.role = role; }

    public Long getUserId() { return userId; }
    public void setUserId(Long userId) { this.userId = userId; }

    /** Alias for userId — used by the React frontend which expects 'id' */
    public Long getId() { return userId; }
}
