package com.example.order;

import java.math.BigDecimal;

/** Ответ menu-service на GET /dishes/{id}. */
public record DishDto(Long id, String name, BigDecimal price, boolean available) {
}
