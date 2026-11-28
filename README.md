# Заказ еды: три микросервиса + PostgreSQL в Docker Compose

Контрольная точка «Инструментальные средства»: система из трёх сервисов на Java (Spring Boot), общая база PostgreSQL как отдельный сервис Docker Compose, данные хранятся в volume `db_data`.

## Тема и идея

**Тема проекта - заказ еды** (кафе или доставка): меню, приём заказа, работа кухни.

> Перед сдачей подтвердите, что тема зафиксирована за вами и не совпадает с работами других участников группы (этап 1-2 задания).

Система решает задачу: клиент выбирает блюда из меню, система сама считает сумму по актуальным ценам, передаёт заказ на кухню, а повар меняет статус готовности, и клиент видит его в заказе.

**Минимальный пользовательский сценарий**

1. Менеджер добавляет блюда в меню.
2. Клиент оформляет заказ на выбранные блюда и получает сумму и статус `IN_KITCHEN`.
3. Заказ автоматически появляется на кухне как тикет.
4. Повар переводит тикет в `COOKING`, затем в `READY`.
5. Клиент запрашивает заказ и видит статус `READY`.
6. После `docker compose down` и `up` все данные на месте.

## Сервисы

| Сервис | Порт | Ответственность | Таблицы |
|---|---|---|---|
| `menu-service` | 8081 | Каталог блюд: название, цена, доступность (CRUD) | `dishes` |
| `order-service` | 8082 | Приём заказов, расчёт суммы, статус заказа | `orders`, `order_items` |
| `kitchen-service` | 8083 | Очередь заказов на кухне, статусы готовки | `kitchen_tickets` |
| `db` | - | PostgreSQL 16 (`postgres:16`), volume `db_data` | - |

Технологии: Java 21, Spring Boot 3.3 (Web, Data JPA, Validation), PostgreSQL 16, Maven, Docker, Docker Compose.

## Как сервисы взаимодействуют (HTTP/JSON)

```
Клиент ──POST /orders──▶ order-service ──GET /dishes/{id}──▶ menu-service
                              │
                              ├──POST /tickets──▶ kitchen-service
                              ▲                         │
                              └──PUT /orders/{id}/status┘  (повар меняет статус тикета)
```

- `order-service` -> `menu-service`: для каждой позиции узнаёт название, цену и доступность. Клиент цены не передаёт, поэтому подменить их нельзя.
- `order-service` -> `kitchen-service`: после сохранения заказа создаёт тикет (`POST /tickets`).
- `kitchen-service` -> `order-service`: при смене статуса тикета сообщает заказу новый статус (`PUT /orders/{id}/status`).
- Адреса соседей задаются переменными окружения `MENU_SERVICE_URL`, `KITCHEN_SERVICE_URL`, `ORDER_SERVICE_URL` (в Compose это имена сервисов: Docker DNS внутри сети `food-net`).
- Таймауты HTTP-клиентов: 3 с на соединение, 5 с на ответ.

Поведение при сбоях:

| Ситуация | Результат |
|---|---|
| Блюда нет в меню | 400, заказ не создаётся |
| Блюдо `available=false` | 409, заказ не создаётся |
| `menu-service` недоступен | 502, заказ не создаётся |
| `kitchen-service` недоступен при создании | заказ сохранён со статусом `NEW`, ответ 201 |
| `order-service` недоступен при смене статуса на кухне | 502, тикет не меняется (статусы не расходятся) |
| Недопустимый переход статуса тикета | 409 (допустимо только `QUEUED -> COOKING -> READY`) |

## База данных

Один контейнер `db` (`postgres:16`), база `app`, пользователь `postgres`, пароль `1234` (учебные значения). Каждый сервис владеет только своими таблицами и создаёт их при старте (`ddl-auto: update`). Файлы PostgreSQL лежат в именованном volume `db_data` (`/var/lib/postgresql/data`), поэтому данные переживают `docker compose down`. Удалить данные можно только командой `docker compose down -v`.

## Структура репозитория

```
food-order-system/
├── menu-service/        Dockerfile, pom.xml, src/ (Dish, DishController, ...)
├── order-service/       Dockerfile, pom.xml, src/ (FoodOrder, OrderService, MenuClient, KitchenClient, ...)
├── kitchen-service/     Dockerfile, pom.xml, src/ (KitchenTicket, TicketService, OrderClient, ...)
├── docker-compose.yml   db + 3 сервиса, сеть food-net, volume db_data
├── scripts/
│   ├── scenario.sh      минимальный сценарий через curl
│   └── verify.sh        полная проверка с нуля, пишет подтверждения в docs/verification/
├── postman/             коллекция Postman
├── docs/
│   ├── architecture.drawio   схема C4 (3 страницы), открывается в diagrams.net
│   ├── architecture.png      экспорт: Context + Container + Component
│   ├── c4-*.png / c4-*.svg   каждый уровень отдельно
│   ├── build_diagrams.py     генератор схем (необязательно)
│   ├── defense.md            шпаргалка для защиты
│   └── verification/         сюда verify.sh сохраняет вывод команд
└── README.md
```

## Запуск

Нужен Docker Desktop или Docker Engine с Compose.

```bash
docker compose up --build
```

Первая сборка занимает несколько минут (Maven скачивает зависимости). В другом терминале:

```bash
docker compose ps
docker compose logs -f
```

Остановка (данные сохраняются): `docker compose down`. С удалением данных: `docker compose down -v`.

## Архитектура C4

Файл `docs/architecture.drawio` (три страницы), экспорт `docs/architecture.png`.

1. **Context** - система целиком и люди вокруг неё (клиент, повар, менеджер).
2. **Container** - три сервиса и база, их протоколы (HTTP/JSON, JDBC) и порты.
3. **Component** - внутреннее устройство `order-service`: контроллер, сервис, два HTTP-клиента, репозиторий.

![C4](docs/architecture.png)

## API

### menu-service (8081)

| Метод | URL | Результат |
|---|---|---|
| GET | `/dishes` | список блюд |
| GET | `/dishes/{id}` | блюдо или 404 |
| POST | `/dishes` | создать, 201 |
| PUT | `/dishes/{id}` | изменить |
| DELETE | `/dishes/{id}` | удалить, 204 |

### order-service (8082)

| Метод | URL | Результат |
|---|---|---|
| POST | `/orders` | создать заказ, 201 (400, 409, 502 при ошибках) |
| GET | `/orders`, `/orders/{id}` | список или заказ (404) |
| PUT | `/orders/{id}/status` | сменить статус (вызывает kitchen-service) |

### kitchen-service (8083)

| Метод | URL | Результат |
|---|---|---|
| GET | `/tickets`, `/tickets?orderId=1`, `/tickets/{id}` | тикеты |
| POST | `/tickets` | создать тикет (вызывает order-service) |
| PUT | `/tickets/{id}/status` | `COOKING` или `READY`, сообщает статус заказу |

## Примеры curl

```bash
# 1. Меню
curl -X POST http://localhost:8081/dishes -H "Content-Type: application/json" \
  -d '{"name":"Пицца Маргарита","price":450,"available":true}'
curl http://localhost:8081/dishes

# 2. Заказ: 2 штуки блюда с id=1 (цена берётся из меню)
curl -X POST http://localhost:8082/orders -H "Content-Type: application/json" \
  -d '{"customerName":"Иван","items":[{"dishId":1,"quantity":2}]}'

# 3. Кухня получила тикет
curl "http://localhost:8083/tickets?orderId=1"

# 4. Повар меняет статус, order-service узнаёт об этом
curl -X PUT http://localhost:8083/tickets/1/status -H "Content-Type: application/json" -d '{"status":"COOKING"}'
curl -X PUT http://localhost:8083/tickets/1/status -H "Content-Type: application/json" -d '{"status":"READY"}'

# 5. Проверка статуса заказа
curl http://localhost:8082/orders/1
```

В Windows PowerShell используйте `curl.exe` и экранируйте кавычки в JSON, либо Git Bash, либо Postman (коллекция `postman/food-order.postman_collection.json`: Import, затем запускать папки сверху вниз, id подставляются сами).

## Проверка и подтверждения

Автоматически (нужен bash: Linux, macOS, Git Bash или WSL):

```bash
bash scripts/verify.sh
```

Скрипт поднимает систему, выполняет сценарий, делает `docker compose down` и `up`, проверяет данные и сохраняет вывод:

| Файл | Что подтверждает |
|---|---|
| `docs/verification/compose-ps.txt` | `db` и три сервиса запущены |
| `docs/verification/api-check.txt` | сценарий, взаимодействие сервисов, ошибки 400, 409 |
| `docs/verification/persistence-check.txt` | данные сохранились после перезапуска, содержимое таблицы `orders` |
| `docs/verification/compose-logs.txt` | вывод `docker compose logs` |

Только сценарий (система уже запущена): `bash scripts/scenario.sh`.

Посмотреть данные прямо в базе:

```bash
docker exec -it food-db psql -U postgres -d app -c "SELECT * FROM dishes;"
docker exec -it food-db psql -U postgres -d app -c "SELECT * FROM orders;"
docker exec -it food-db psql -U postgres -d app -c "SELECT * FROM kitchen_tickets;"
```

## Ограничения (учебный проект)

- Одна база `app` на все сервисы (у каждого свои таблицы, внешних ключей между сервисами нет). В продакшене у каждого сервиса была бы своя база.
- Нет авторизации и повторной отправки заказа на кухню, если она была недоступна.
- Пароль БД хранится в `docker-compose.yml` открытым текстом.
