package com.example.kitchen;

import jakarta.validation.constraints.NotNull;

public record StatusRequest(@NotNull TicketStatus status) {
}
