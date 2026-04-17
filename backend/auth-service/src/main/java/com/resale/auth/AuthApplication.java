package com.resale.auth;

import com.resale.auth.model.Role;
import com.resale.auth.model.User;
import com.resale.auth.repository.UserRepository;
import org.springframework.boot.CommandLineRunner;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;
import org.springframework.security.crypto.password.PasswordEncoder;

@SpringBootApplication
public class AuthApplication {
    public static void main(String[] args) {
        SpringApplication.run(AuthApplication.class, args);
    }

    @Bean
    CommandLineRunner seedAdmin(UserRepository userRepository, PasswordEncoder passwordEncoder) {
        return args -> {
            if (userRepository.findByEmail("admin@resale.ai").isEmpty()) {
                User admin = new User();
                admin.setEmail("admin@resale.ai");
                admin.setPassword(passwordEncoder.encode("admin123"));
                admin.setName("System Admin");
                admin.setRole(Role.ADMIN);
                userRepository.save(admin);
                System.out.println("[AUTH] Default admin created: admin@resale.ai / admin123");
            }
        };
    }
}
