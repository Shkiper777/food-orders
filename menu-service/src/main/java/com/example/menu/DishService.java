package com.example.menu;

import org.springframework.data.domain.Sort;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

import java.math.RoundingMode;
import java.util.List;

@Service
public class DishService {

    private final DishRepository repository;

    public DishService(DishRepository repository) {
        this.repository = repository;
    }

    public List<Dish> findAll() {
        return repository.findAll(Sort.by("id"));
    }

    public Dish findById(Long id) {
        return repository.findById(id).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.NOT_FOUND, "Блюдо id=" + id + " не найдено"));
    }

    public Dish create(DishRequest request) {
        Dish dish = new Dish();
        apply(dish, request);
        return repository.save(dish);
    }

    public Dish update(Long id, DishRequest request) {
        Dish dish = findById(id);
        apply(dish, request);
        return repository.save(dish);
    }

    public void delete(Long id) {
        repository.delete(findById(id));
    }

    private void apply(Dish dish, DishRequest request) {
        dish.setName(request.name().trim());
        dish.setPrice(request.price().setScale(2, RoundingMode.HALF_UP));
        dish.setAvailable(request.available() == null || request.available());
    }
}
