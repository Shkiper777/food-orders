package com.example.order;

import jakarta.validation.constraints.NotNull;

/** Тело запроса PUT /orders/{id}/status (его шлёт kitchen-service). */
public record StatusRequest(@NotNull OrderStatus status) {
}
