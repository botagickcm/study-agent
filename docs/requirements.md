# Учебный агент (study-agent)

Личный веб-кабинет студента NU: дедлайны и материалы из Moodle, список дел с планированием, оценки и калькулятор «сколько нужно на финале». Telegram-бот только присылает напоминания.

Пет-проект для обучения и портфолио. Автор переходит на Python с Go и учит микросервисы, Redis, WebSocket, RabbitMQ, Celery, gRPC, Keycloak, Docker и Kubernetes.

## Режим работы с автором (важно)

- Автор пишет код сама. Не пиши и не правь код, если тебя явно не попросили.
- По умолчанию: объясняй подход простыми словами, давай подсказки, делай ревью её кода.
- Без спроса можно только рутину, которую автор явно отдала: Dockerfile, compose, Helm-шаблоны, CI, генерация кода (grpc_tools, alembic autogenerate), поиск ошибок сборки и запуска.
- Автор новичок в Python: объясняй термины, не вываливай большие куски кода.
- Общайся по-русски.

## Стек

- Python 3.12, менеджер uv (workspace), ruff, mypy, pytest, testcontainers.
- FastAPI + uvicorn, Pydantic v2, pydantic-settings.
- PostgreSQL 16, SQLAlchemy 2.0 (async) + asyncpg, Alembic. У каждого сервиса своя схема.
- Redis 7 (redis.asyncio): кэш, лимиты, блокировки, коды привязки Telegram, Pub/Sub для WebSocket.
- RabbitMQ 4 + FastStream: события между сервисами (topic exchange `events`).
- Celery (брокер RabbitMQ, backend Redis): периодическая синхронизация Moodle. Beat — одна реплика.
- gRPC (grpcio) для синхронных вызовов web-api → tasks/grades.
- Keycloak (OIDC, JWT RS256), MinIO, Elasticsearch — на поздних этапах.
- Фронт: React + Vite + TypeScript.
- Docker Compose локально, потом k3d → Helm → GitHub Actions → Argo CD. Prometheus, Grafana, OpenTelemetry.

## Структура

```
pyproject.toml          # корень uv workspace
libs/common/            # общее: настройки, логи, клиенты Redis/RabbitMQ
services/<сервис>/      # web-api, moodle-sync, tasks, grades, realtime, notifier
  pyproject.toml
  src/<пакет>/
  tests/
  Dockerfile
proto/                  # gRPC-контракты
deploy/compose.yaml
web/                    # React
docs/
```

Правила: сервис не импортирует код другого сервиса (только libs/common), не читает чужие таблицы. События — через outbox, обработчики идемпотентны (`processed_events` по `event_id`). У каждого сервиса `/health` и `/ready`.

## Moodle API (moodle.nu.edu.kz, Moodle 5.1.4)

Подробности: docs/moodle-api.md.
- POST `/webservice/rest/server.php`, form-urlencoded: `wstoken`, `wsfunction`, `moodlewsrestformat=json`.
- Ошибки приходят с HTTP 200 и `errorcode` в теле — проверять всегда.
- Ответ 0,3–30 с, бывают зависания: таймауты, повторы с backoff, не больше 5 запросов одновременно, не чаще раза в 2 часа на курс.
- Числа только из raw-полей; необязательные поля — `X | None = None` («нет оценки» ≠ 0). `userfullname` не хранить.
- `weightraw` — доля внутри родительской категории; вес в курсе = произведение по цепочке. В части курсов весов нет — вводятся вручную.

## Секреты

Только в `.env` (в .gitignore). Никогда не выводить токены в консоль, логи и файлы.
