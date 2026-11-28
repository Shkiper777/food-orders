package com.example.order;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.data.domain.Sort;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClientException;
import org.springframework.web.server.ResponseStatusException;

import java.math.BigDecimal;
import java.util.List;

@Service
public class OrderService {

    private static final Logger log = LoggerFactory.getLogger(OrderService.class);

    private final OrderRepository repository;
    private final MenuClient menuClient;
    private final KitchenClient kitchenClient;

    public OrderService(OrderRepository repository, MenuClient menuClient, KitchenClient kitchenClient) {
        this.repository = repository;
        this.menuClient = menuClient;
        this.kitchenClient = kitchenClient;
    }

    public List<FoodOrder> findAll() {
        return repository.findAll(Sort.by("id"));
    }

    public FoodOrder findById(Long id) {
        return repository.findById(id).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.NOT_FOUND, "Заказ id=" + id + " не найден"));
    }

    /**
     * Создание заказа:
     * 1) для каждой позиции спрашиваем menu-service (цена, доступность);
     * 2) считаем сумму и сохраняем заказ в PostgreSQL со статусом NEW;
     * 3) отправляем заказ на кухню (kitchen-service) и ставим статус IN_KITCHEN.
     * Если кухня недоступна, заказ остаётся в базе со статусом NEW.
     */
    public FoodOrder create(OrderRequest request) {
        FoodOrder order = new FoodOrder();
        order.setCustomerName(request.customerName().trim());
        BigDecimal total = BigDecimal.ZERO;

        for (OrderRequest.Item item : request.items()) {
            DishDto dish = menuClient.getDish(item.dishId());
            if (!dish.available()) {
                throw new ResponseStatusException(HttpStatus.CONFLICT,
                        "Блюдо \"" + dish.name() + "\" сейчас недоступно");
            }
            order.getItems().add(new OrderItem(dish.id(), dish.name(), dish.price(), item.quantity()));
            total = total.add(dish.price().multiply(BigDecimal.valueOf(item.quantity())));
        }
        order.setTotal(total);
        order = repository.save(order);

        try {
            kitchenClient.sendTicket(order);
            order.setStatus(OrderStatus.IN_KITCHEN);
            order = repository.save(order);
        } catch (RestClientException e) {
            log.warn("Заказ {} сохранён, но кухня недоступна: {}", order.getId(), e.getMessage());
        }
        return order;
    }

    /** Вызывается kitchen-service при смене статуса тикета. */
    public FoodOrder updateStatus(Long id, OrderStatus status) {
        FoodOrder order = findById(id);
        order.setStatus(status);
        return repository.save(order);
    }
}
