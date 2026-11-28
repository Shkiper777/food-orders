#!/usr/bin/env bash
# Полная проверка с нуля. Результаты пишутся в docs/verification/:
#   compose-ps.txt, api-check.txt, persistence-check.txt, compose-logs.txt
# Запуск из корня проекта: bash scripts/verify.sh
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=docs/verification
mkdir -p "$OUT"

wait_all() {
  echo "Жду запуск сервисов и фронтенда..."
  for _ in $(seq 1 90); do
    if curl -s -o /dev/null -f http://localhost:8081/dishes \
      && curl -s -o /dev/null -f http://localhost:8082/orders \
      && curl -s -o /dev/null -f http://localhost:8083/tickets \
      && curl -s -o /dev/null -f http://localhost:8080/api/orders/orders; then
      echo "Все сервисы готовы"; return 0
    fi
    sleep 2
  done
  echo "Сервисы не поднялись за 180 секунд" >&2
  docker compose logs --no-color | tail -n 60 >&2
  exit 1
}

echo ">>> 1. docker compose up"
docker compose up -d --build
wait_all

echo ">>> 2. docker compose ps"
docker compose ps | tee "$OUT/compose-ps.txt"

echo ">>> 3. Пользовательский сценарий и проверка API"
bash scripts/scenario.sh | tee "$OUT/api-check.txt"
{
  echo
  echo "=== Фронтенд: страница и прокси к сервисам ==="
  echo "\$ curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/"
  curl -s -o /dev/null -w 'HTTP %{http_code}\n' http://localhost:8080/
  echo "\$ curl http://localhost:8080/api/orders/orders   (через nginx, как из браузера)"
  curl -s http://localhost:8080/api/orders/orders; echo
} | tee -a "$OUT/api-check.txt"

echo ">>> 4. Перезапуск: docker compose down, затем up (volume db_data сохраняется)"
{
  echo "\$ docker compose down"
  docker compose down 2>&1
  echo
  echo "\$ docker compose up -d"
  docker compose up -d 2>&1
} | tee "$OUT/persistence-check.txt"
wait_all

{
  echo
  echo "\$ docker compose ps"
  docker compose ps
  for url in http://localhost:8081/dishes http://localhost:8082/orders http://localhost:8083/tickets; do
    echo
    echo "\$ curl $url   (после перезапуска)"
    curl -s "$url"
    echo
  done
  echo
  echo "\$ docker exec food-db psql -U postgres -d app -c \"SELECT id, customer_name, status, total FROM orders;\""
  docker exec food-db psql -U postgres -d app -c "SELECT id, customer_name, status, total FROM orders;"
} | tee -a "$OUT/persistence-check.txt"

echo ">>> 5. docker compose logs"
docker compose logs --no-color > "$OUT/compose-logs.txt"
echo "Готово. Подтверждения лежат в $OUT/"
