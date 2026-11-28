package com.example.order;

import jakarta.validation.Valid;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;

import java.util.List;

/** Тело запроса POST /orders. Цены клиент не передаёт: они берутся из menu-service. */
public record OrderRequest(
        @NotBlank String customerName,
        @NotEmpty List<@Valid Item> items) {

    public record Item(@NotNull Long dishId, @Min(1) int quantity) {
    }
}
