package com.example.order;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.client.HttpClientErrorException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.server.ResponseStatusException;

/** HTTP-клиент к menu-service: узнаёт название, цену и доступность блюда. */
@Component
public class MenuClient {

    private final RestClient client;

    public MenuClient(@Value("${menu-service.url}") String baseUrl) {
        this.client = HttpClients.create(baseUrl);
    }

    /** GET /dishes/{id}. Нет блюда - 400, menu-service недоступен - 502. */
    public DishDto getDish(Long id) {
        try {
            return client.get().uri("/dishes/{id}", id).retrieve().body(DishDto.class);
        } catch (HttpClientErrorException.NotFound e) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Блюда id=" + id + " нет в меню");
        } catch (RestClientException e) {
            throw new ResponseStatusException(HttpStatus.BAD_GATEWAY,
                    "menu-service недоступен: " + e.getMessage());
        }
    }
}
