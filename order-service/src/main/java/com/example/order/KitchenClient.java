package com.example.order;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

import java.util.List;
import java.util.Map;

/** HTTP-клиент к kitchen-service: отправляет заказ на кухню. */
@Component
public class KitchenClient {

    private final RestClient client;

    public KitchenClient(@Value("${kitchen-service.url}") String baseUrl) {
        this.client = HttpClients.create(baseUrl);
    }

    /** POST /tickets. Исключение RestClientException обрабатывает вызывающий код. */
    public void sendTicket(FoodOrder order) {
        List<Map<String, Object>> items = order.getItems().stream()
                .map(i -> Map.<String, Object>of("dishName", i.getDishName(), "quantity", i.getQuantity()))
                .toList();
        client.post()
                .uri("/tickets")
                .body(Map.of("orderId", order.getId(), "items", items))
                .retrieve()
                .toBodilessEntity();
    }
}
