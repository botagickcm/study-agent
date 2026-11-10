# Учебный агент (studyagent)

Личный веб-кабинет студента NU: дедлайны и материалы из Moodle, список дел с планированием, оценки и калькулятор «сколько нужно на финале». Telegram-бот только присылает напоминания.

Это пет-проект для портфолио. Автор — бэкенд-разработчик на Go, цель — на практике освоить микросервисы, Kafka, Redis, gRPC, Kubernetes, а также React.

## Режим работы с автором

- Рутину (структура папок, Makefile, Dockerfile, docker-compose, генерация кода, проверки API) делай сам.
- Ключевые куски (outbox, Kafka-консьюмеры, авторизация, доменная логика) сначала объясни: подход и альтернативы. Пиши код, только если автор попросит; иначе делай ревью её кода.
- Объясняй «почему так», а не только «что сделать».
- Общайся по-русски.

## Стек

- Go 1.23+, один `go.mod` на весь репозиторий, отдельный бинарник на сервис.
- PostgreSQL 16, у каждого сервиса своя схема. pgx + sqlc, миграции goose.
- Kafka в режиме KRaft (один брокер), клиент `franz-go`.
- Redis 7 (go-redis v9): сессии, кэш ответов Moodle, rate limit, распределённые блокировки.
- gRPC + protobuf, генерация через `buf`, `buf lint` и `buf breaking` в CI.
- HTTP: `net/http` + `chi`. Публичный API — REST/JSON с OpenAPI-спецификацией; из неё генерируется TypeScript-клиент для фронта.
- Фронтенд: React + Vite + TypeScript (SPA), TanStack Query, React Router, Tailwind + shadcn/ui.
- Конфиг через переменные окружения (`caarlos0/env`), логи `log/slog` в JSON с `request_id`.
- Тесты: `testing` + `testify`, интеграционные через `testcontainers-go`.
- Линтер `golangci-lint`. CI — GitHub Actions.
- Позже: k3d локально → k3s на VPS, Helm, Argo CD, Prometheus + Grafana, OpenTelemetry.

## Сервисы

| Сервис | Отвечает за |
| --- | --- |
| web-api | HTTP API для фронта, вход через Telegram Login Widget, сессии в Redis (HttpOnly cookie); ходит в сервисы по gRPC |
| moodle-sync | опрос Moodle, снимки курсов и diff, публикация событий в Kafka |
| tasks | задачи, дедлайны, планирование (`planned_for`), напоминания; gRPC API |
| grades | оценки: курсы → категории с весами → работы с баллами; калькулятор финала; gRPC API |
| notifier | слушает `reminder.due`, шлёт сообщения в Telegram, кнопка «Сделано» |

Правила:
- `internal/<сервис>` не импортирует `internal/<другой сервис>`. Общение только через gRPC или Kafka. Общий код только в `internal/platform`.
- Сервис не читает чужие таблицы.
- Каждое событие пишется через outbox в той же транзакции, что и изменение данных.
- Консьюмеры идемпотентны: `event_id` в таблице `processed_events`, offset коммитится только после обработки. Повторы с backoff, после N неудач — топик `*.dlq`.
- У каждого сервиса `/healthz`, `/readyz` и graceful shutdown.

Топики Kafka: `moodle.assignment.upserted`, `moodle.module.detected`, `moodle.grade.updated`, `task.deadline_changed`, `reminder.due`.

## Структура репозитория

```
cmd/<сервис>/main.go
internal/<сервис>/...          # moodlesync, tasks, grades, webapi, notifier
internal/platform/...          # config, logger, postgres, kafka, outbox, redis
proto/                         # gRPC-контракты
migrations/<сервис>/
deploy/                        # docker-compose, позже Helm
web/                           # React + Vite
docs/
```

Пакеты называются в единственном числе (`config`, а не `configs`).

## Доменная модель

- У задачи две даты: `due_at` (дедлайн из Moodle или свой) и `planned_for` (день, когда автор планирует её делать). Экран «Сегодня» = запланированное на сегодня + горящие дедлайны.
- `source` у задачи: `moodle` / `manual`. У оценки и веса: `moodle` / `manual`; ручное значение переопределяет Moodle.
- Время хранится в `timestamptz` (UTC), показывается в UTC+5 (Астана).

## Moodle API (moodle.nu.edu.kz)

- REST: `$MOODLE_URL/webservice/rest/server.php?moodlewsrestformat=json&wstoken=...&wsfunction=...`
- Токен получается через `/login/token.php?service=moodle_mobile_app` по логину и паролю.
- Сервер иногда отвечает медленно: таймаут 60 с, повторы с backoff, не чаще одного запроса к курсу раз в 2 часа.
- Проверенно доступные функции:
  - дедлайны: `core_calendar_get_action_events_by_timesort` (задания, тесты, форумы по всем курсам; поле `action.name` — подпись кнопки, не название задания; `timesort` — Unix-секунды);
  - задания и тесты: `mod_assign_get_assignments`, `mod_assign_get_submission_status`, `mod_quiz_get_quizzes_by_courses`;
  - курсы и материалы: `core_enrol_get_users_courses` (бывает медленным), `core_course_get_contents`, `core_course_get_updates_since`, `core_course_check_updates`;
  - оценки: `gradereport_overview_get_course_grades`, `gradereport_user_get_grade_items`, `gradereport_user_get_grades_table`.
- Веса в `gradereport_user_get_grade_items` проверены: зависят от курса — поля `weightraw`/`weightformatted` либо есть, либо отсутствуют целиком; `weightraw` — доля внутри родительской категории. Подробности — [moodle-api.md](moodle-api.md).

## Секреты

- Только в `.env` (в `.gitignore`): `MOODLE_URL`, `MOODLE_TOKEN`, `MOODLE_USER_ID`, позже `TELEGRAM_BOT_TOKEN`.
- Никогда не выводи токены в консоль, логи и файлы, кроме `.env`.
- Токены Moodle в базе хранятся зашифрованными (AES-GCM).

## Порядок работы (MVP)

1. Структура репозитория, Makefile (`make up`, `make lint`, `make test`), docker-compose с PostgreSQL, Kafka (KRaft), Redis и Kafka UI.
2. moodle-sync: клиент Moodle с таймаутами и повторами, сохранение курсов и дедлайнов, outbox → Kafka.
3. tasks: консьюмер событий, задачи без дублей (ключ — id модуля Moodle), `planned_for`, напоминания, gRPC API.
4. web-api + фронт: вход через Telegram, экраны «Сегодня», «Неделя», «Все задачи», ручное добавление.
5. grades: импорт из Moodle, ручные веса и баллы, калькулятор финала.
6. notifier: напоминания в Telegram за 3 дня, 1 день и 3 часа.


## Режим работы с автором

- Автор пишет код сама. Не пиши и не правь код, если тебя явно не попросили.
- По умолчанию: объясняй подход, давай подсказки, делай ревью её кода.
- Без спроса можно только рутину, которую автор явно отдала: шаблонные файлы,
  генерацию кода (sqlc, buf), проверки API, поиск ошибок сборки.
- Объясняй «почему так». Общайся по-русски.