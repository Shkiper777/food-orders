package com.example.kitchen;

import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.net.URI;
import java.util.List;

@RestController
@RequestMapping("/tickets")
public class TicketController {

    private final TicketService service;

    public TicketController(TicketService service) {
        this.service = service;
    }

    @GetMapping
    public List<KitchenTicket> list(@RequestParam(required = false) Long orderId) {
        return service.find(orderId);
    }

    @GetMapping("/{id}")
    public KitchenTicket get(@PathVariable Long id) {
        return service.findById(id);
    }

    @PostMapping
    public ResponseEntity<KitchenTicket> create(@Valid @RequestBody TicketRequest request) {
        KitchenTicket created = service.create(request);
        return ResponseEntity.created(URI.create("/tickets/" + created.getId())).body(created);
    }

    @PutMapping("/{id}/status")
    public KitchenTicket changeStatus(@PathVariable Long id, @Valid @RequestBody StatusRequest request) {
        return service.changeStatus(id, request.status());
    }
}
