package com.example.kitchen;

import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.stream.Collectors;

@Service
public class TicketService {

    private final TicketRepository repository;
    private final OrderClient orderClient;

    public TicketService(TicketRepository repository, OrderClient orderClient) {
        this.repository = repository;
        this.orderClient = orderClient;
    }

    public List<KitchenTicket> find(Long orderId) {
        return orderId == null ? repository.findAll(org.springframework.data.domain.Sort.by("id"))
                : repository.findByOrderIdOrderById(orderId);
    }

    public KitchenTicket findById(Long id) {
        return repository.findById(id).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.NOT_FOUND, "Тикет id=" + id + " не найден"));
    }

    /** Вызывается order-service: принять заказ на кухню. */
    public KitchenTicket create(TicketRequest request) {
        if (repository.existsByOrderId(request.orderId())) {
            throw new ResponseStatusException(HttpStatus.CONFLICT,
                    "Для заказа " + request.orderId() + " тикет уже существует");
        }
        KitchenTicket ticket = new KitchenTicket();
        ticket.setOrderId(request.orderId());
        ticket.setItems(request.items().stream()
                .map(i -> i.quantity() + " x " + i.dishName())
                .collect(Collectors.joining(", ")));
        return repository.save(ticket);
    }

    /**
     * Повар меняет статус. Сначала уведомляем order-service: если он недоступен,
     * тикет не меняется и кухня и заказ не расходятся по статусам.
     */
    public KitchenTicket changeStatus(Long id, TicketStatus next) {
        KitchenTicket ticket = findById(id);
        boolean allowed = (ticket.getStatus() == TicketStatus.QUEUED && next == TicketStatus.COOKING)
                || (ticket.getStatus() == TicketStatus.COOKING && next == TicketStatus.READY);
        if (!allowed) {
            throw new ResponseStatusException(HttpStatus.CONFLICT,
                    "Недопустимый переход статуса: " + ticket.getStatus() + " -> " + next);
        }
        orderClient.updateStatus(ticket.getOrderId(), next.name());
        ticket.setStatus(next);
        return repository.save(ticket);
    }
}
