# Заказ еды

Учебный проект: маленькая система заказа еды из трёх сервисов и базы данных. Всё запускается одной командой через Docker Compose.

## Как это работает

Клиент выбирает блюда из меню, система сама считает сумму и отправляет заказ на кухню. Повар отмечает, что заказ готовится и что он готов, и клиент видит новый статус.

## Из чего состоит

| Сервис | Порт | Что делает |
|---|---|---|
| `menu-service` | 8081 | Хранит блюда, цены и наличие |
| `order-service` | 8082 | Принимает заказы, считает сумму, хранит статус |
| `kitchen-service` | 8083 | Ведёт очередь заказов на кухне |
| `db` | - | PostgreSQL 16, данные лежат в volume `db_data` |

Сервисы общаются по HTTP:
- `order-service` спрашивает у `menu-service` цену блюда и отправляет заказ в `kitchen-service`;
- `kitchen-service` при смене статуса сообщает его обратно в `order-service`.

Сделано на Java 21, Spring Boot, PostgreSQL и Docker.

## Запуск

Нужен Docker Desktop

```bash
docker compose up --build
```

Первая сборка занимает несколько минут. Проверить, что всё работает: `docker compose ps`.

Остановить: `docker compose down`. Данные в базе при этом остаются. Удалить вместе с данными: `docker compose down -v`.

## Попробовать

Самый простой способ - готовый сценарий:

```bash
bash scripts/scenario.sh
```

Или вручную:

```bash
# добавить блюдо
curl -X POST http://localhost:8081/dishes -H "Content-Type: application/json" \
  -d '{"name":"Пицца Маргарита","price":450,"available":true}'

# сделать заказ (2 пиццы)
curl -X POST http://localhost:8082/orders -H "Content-Type: application/json" \
  -d '{"customerName":"Иван","items":[{"dishId":1,"quantity":2}]}'

# повар берёт заказ в работу, потом заканчивает
curl -X PUT http://localhost:8083/tickets/1/status -H "Content-Type: application/json" -d '{"status":"COOKING"}'
curl -X PUT http://localhost:8083/tickets/1/status -H "Content-Type: application/json" -d '{"status":"READY"}'

# посмотреть заказ: статус READY
curl http://localhost:8082/orders/1
```

Для Postman есть готовая коллекция: `postman/food-order.postman_collection.json`.

## Данные не пропадают

```bash
docker compose down
docker compose up -d
curl http://localhost:8082/orders
```

Заказы на месте, потому что база хранится в volume `db_data`.

## Схема архитектуры

Схема C4 (Context, Container, Component) лежит в `docs/architecture.drawio`, картинка - `docs/architecture.png`.

## Проверка одной командой

```bash
bash scripts/verify.sh
```

Скрипт запускает систему, прогоняет сценарий, перезапускает контейнеры и сохраняет вывод в `docs/verification/` для защиты.