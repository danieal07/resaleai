package com.resale.product.repository;

import com.resale.product.model.Product;
import com.resale.product.model.ProductStatus;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;

public interface ProductRepository extends JpaRepository<Product, Long> {
    List<Product> findByStatus(ProductStatus status);
    List<Product> findBySellerId(Long sellerId);
    List<Product> findByStatusAndCategory(ProductStatus status, String category);
}
