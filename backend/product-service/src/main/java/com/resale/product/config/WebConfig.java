package com.resale.product.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.servlet.config.annotation.ResourceHandlerRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

import java.nio.file.Path;
import java.nio.file.Paths;

/**
 * Serves uploaded product images as static resources.
 *
 * Files are stored at ${upload.path} (default: ./data/uploads).
 * They are accessible via GET /uploads/{filename} on the product-service port,
 * which the API gateway routes from /uploads/** → product-service:8082.
 */
@Configuration
public class WebConfig implements WebMvcConfigurer {

    @Value("${upload.path:./data/uploads}")
    private String uploadPath;

    @Override
    public void addResourceHandlers(ResourceHandlerRegistry registry) {
        // Resolve to an absolute file:// URI so Spring can serve from the filesystem
        Path absPath = Paths.get(uploadPath).toAbsolutePath();
        String resourceLocation = "file:" + absPath.toString() + "/";

        registry.addResourceHandler("/uploads/**")
                .addResourceLocations(resourceLocation)
                .setCachePeriod(3600);  // cache 1 hour in browser
    }
}
