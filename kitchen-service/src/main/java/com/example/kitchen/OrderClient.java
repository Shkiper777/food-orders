package com.example.kitchen;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.server.ResponseStatusException;

import java.net.http.HttpClient;
import java.time.Duration;
import java.util.Map;
import org.springframework.http.client.JdkClientHttpRequestFactory;

/** HTTP-клиент к order-service: сообщает ему, что статус заказа изменился. */
@Component
public class OrderClient {

    private final RestClient client;

    public OrderClient(@Value("${order-service.url}") String baseUrl) {
        HttpClient jdk = HttpClient.newBuilder()
                .version(HttpClient.Version.HTTP_1_1)
                .connectTimeout(Duration.ofSeconds(3))
                .build();
        JdkClientHttpRequestFactory factory = new JdkClientHttpRequestFactory(jdk);
        factory.setReadTimeout(Duration.ofSeconds(5));
        this.client = RestClient.builder().baseUrl(baseUrl).requestFactory(factory).build();
    }

    /** PUT /orders/{id}/status в order-service. При ошибке бросает 502. */
    public void updateStatus(Long orderId, String status) {
        try {
            client.put()
                    .uri("/orders/{id}/status", orderId)
                    .body(Map.of("status", status))
                    .retrieve()
                    .toBodilessEntity();
        } catch (RestClientException e) {
            throw new ResponseStatusException(HttpStatus.BAD_GATEWAY,
                    "order-service не принял смену статуса заказа " + orderId + ": " + e.getMessage());
        }
    }
}
