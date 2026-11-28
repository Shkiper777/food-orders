package com.example.menu;

import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.math.BigDecimal;

/** Тело запроса на создание и изменение блюда. */
public record DishRequest(
        @NotBlank String name,
        @NotNull @DecimalMin("0.01") BigDecimal price,
        Boolean available) {
}
