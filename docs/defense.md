# Шпаргалка для защиты

**Задача и сценарий.** Клиент заказывает еду: система берёт цены из меню, считает сумму, отправляет заказ на кухню, повар меняет статус, клиент видит `READY`. Демонстрация: `bash scripts/scenario.sh`.

**Тема и отличие от других работ.** Заказ еды: связка «меню - заказ - кухня». Скажите, какие темы выбрали остальные, и чем ваша отличается (другая предметная область и другие сущности: блюдо, заказ, тикет кухни).

**Сервисы.**
- `menu-service` - каталог блюд (CRUD), знает цены и доступность.
- `order-service` - принимает заказ, считает сумму, хранит заказы и их статус.
- `kitchen-service` - очередь на кухне, статусы `QUEUED -> COOKING -> READY`.

**Взаимодействие.** По HTTP/JSON, адреса через переменные окружения.
order -> menu (GET /dishes/{id}), order -> kitchen (POST /tickets), kitchen -> order (PUT /orders/{id}/status).
Почему цену берём из меню, а не от клиента: чтобы её нельзя было подменить.
Что будет при сбое: см. таблицу в README (menu недоступен - 502, kitchen недоступна - заказ `NEW`).

**PostgreSQL.** Отдельный сервис `db` (`postgres:16`), healthcheck `pg_isready`, сервисы стартуют после него (`depends_on: service_healthy`). Данные в volume `db_data` -> `/var/lib/postgresql/data`, переживают `down`, удаляются только `down -v`. Сервисы находят базу по имени `db` (Docker DNS в сети `food-net`).

**Dockerfile.** Двухэтапный: образ `maven:3.9-eclipse-temurin-21` собирает jar, образ `eclipse-temurin:21-jre` его запускает. У каждого сервиса свой Dockerfile и порт.

**docker-compose.yml.** Сервисы `db`, `menu-service`, `kitchen-service`, `order-service`; сеть `food-net`; volume `db_data`; environment с параметрами БД и адресами соседей; порты 8081-8083; `depends_on`; `restart: on-failure`.

**Как читать C4.** Context - кто пользуется системой. Container - из каких запускаемых частей она состоит и как они общаются. Component - что внутри одного контейнера (`order-service`). Уровни не смешаны: на Container нет классов, на Component нет людей-как-систем, только вызывающие.

**Как проверялся результат.** `docker compose up --build`, `docker compose ps`, `scripts/scenario.sh` (curl), `docker compose down` + `up`, повторный запрос данных; вывод сохранён в `docs/verification/`.
