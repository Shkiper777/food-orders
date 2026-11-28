#!/usr/bin/env bash
# Минимальный пользовательский сценарий через curl.
# Запуск: bash scripts/scenario.sh   (система должна быть запущена: docker compose up -d)
MENU="${MENU_URL:-http://localhost:8081}"
ORDER="${ORDER_URL:-http://localhost:8082}"
KITCHEN="${KITCHEN_URL:-http://localhost:8083}"
JSON='Content-Type: application/json'

# Печатает команду, выполняет её и показывает HTTP-код
call() { # метод URL [тело]
  local method=$1 url=$2 body=${3:-}
  if [ -n "$body" ]; then echo "\$ curl -X $method $url -d '$body'"; else echo "\$ curl -X $method $url"; fi
  if [ -n "$body" ]; then
    RESP=$(curl -s -w '\nHTTP %{http_code}' -X "$method" "$url" -H "$JSON" -d "$body")
  else
    RESP=$(curl -s -w '\nHTTP %{http_code}' -X "$method" "$url")
  fi
  echo "$RESP"; echo
}
first_id() { echo "$1" | grep -o '"id":[0-9]*' | head -1 | cut -d: -f2; }

echo "=== 1. Меню: добавляем блюда (menu-service) ==="
call POST "$MENU/dishes" '{"name":"Пицца Маргарита","price":450,"available":true}'
PIZZA=$(first_id "$RESP")
call POST "$MENU/dishes" '{"name":"Кола","price":120,"available":true}'
COLA=$(first_id "$RESP")
call POST "$MENU/dishes" '{"name":"Суши-сет","price":900,"available":false}'
SUSHI=$(first_id "$RESP")
call GET "$MENU/dishes"

echo "=== 2. Клиент оформляет заказ (order-service -> menu-service -> kitchen-service) ==="
call POST "$ORDER/orders" "{\"customerName\":\"Иван\",\"items\":[{\"dishId\":$PIZZA,\"quantity\":2},{\"dishId\":$COLA,\"quantity\":1}]}"
ORDER_ID=$(first_id "$RESP")
echo "Ожидаем: HTTP 201, total = 2*450 + 120 = 1020.00, status = IN_KITCHEN"; echo

echo "=== 3. Кухня получила тикет (kitchen-service) ==="
call GET "$KITCHEN/tickets?orderId=$ORDER_ID"
TICKET=$(first_id "$RESP")

echo "=== 4. Повар берёт заказ в работу: kitchen-service -> order-service ==="
call PUT "$KITCHEN/tickets/$TICKET/status" '{"status":"COOKING"}'
call GET "$ORDER/orders/$ORDER_ID"
echo "Ожидаем: у заказа status = COOKING"; echo

echo "=== 5. Заказ готов ==="
call PUT "$KITCHEN/tickets/$TICKET/status" '{"status":"READY"}'
call GET "$ORDER/orders/$ORDER_ID"
echo "Ожидаем: у заказа status = READY"; echo

echo "=== 6. Негативные проверки ==="
echo "-- блюда нет в меню (ожидаем 400)"
call POST "$ORDER/orders" '{"customerName":"Иван","items":[{"dishId":999999,"quantity":1}]}'
echo "-- блюдо недоступно (ожидаем 409)"
call POST "$ORDER/orders" "{\"customerName\":\"Иван\",\"items\":[{\"dishId\":$SUSHI,\"quantity\":1}]}"
echo "-- пустой заказ (ожидаем 400)"
call POST "$ORDER/orders" '{"customerName":"Иван","items":[]}'
echo "-- недопустимый переход READY -> COOKING (ожидаем 409)"
call PUT "$KITCHEN/tickets/$TICKET/status" '{"status":"COOKING"}'
echo "Сценарий завершён. Заказ $ORDER_ID остаётся в PostgreSQL."
