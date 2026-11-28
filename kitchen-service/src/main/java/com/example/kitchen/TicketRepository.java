package com.example.kitchen;

import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface TicketRepository extends JpaRepository<KitchenTicket, Long> {
    boolean existsByOrderId(Long orderId);

    List<KitchenTicket> findByOrderIdOrderById(Long orderId);
}
