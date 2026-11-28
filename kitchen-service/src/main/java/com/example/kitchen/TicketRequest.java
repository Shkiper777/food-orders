package com.example.kitchen;

import jakarta.validation.Valid;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;

import java.util.List;

/** Запрос order-service: принять заказ на кухню. */
public record TicketRequest(
        @NotNull Long orderId,
        @NotEmpty List<@Valid Item> items) {

    public record Item(@NotBlank String dishName, @Min(1) int quantity) {
    }
}
