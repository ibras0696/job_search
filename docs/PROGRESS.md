# PROGRESS.md - статус проекта JobPilot

> Единая карта "что готово / что осталось". Источник правды по прогрессу.
> **ПРАВИЛО:** каждый агент и оркестратор ОБЯЗАН обновлять этот файл после
> завершения своей части (поставить статус, дату, краткую заметку). Не
> обновил PROGRESS.md = задача не закрыта.

**Легенда:** ✅ готово и проверено · 🟡 частично / каркас · ⬜ не начато

Последнее обновление: 2026-06-23 (волна G - де-мок спринт)

---

## 0. Сводка

| Слой | Готово | Осталось |
|---|---|---|
| Инфра / DevOps (Спринт 0) | ✅ | мониторинг-дашборды по факту |
| Backend модули | ✅ 14 из 14 + 5 новых endpoint | прод-харднинг, интеграционные швы |
| Frontend экраны | ✅ 20 из 20 - MOCK-MOCK 64->3 | аватар, tier3-парсинг (нет endpoint) |
| Тесты backend | ✅ 141 сценарных/доменных на реальной БД | растёт с интеграциями |

**Волна G завершена (де-мок):** 61 MOCK-MOCK маркер убран. Оставшиеся 3 - архитектурные заглушки без backend (аватар, tier3-парсинг). Добавлено 5 новых BE endpoint: `POST /auth/change-password`, `DELETE /users/me`, `GET /compliance/export`, `GET /superadmin/analytics/by-platform`, `GET /superadmin/users/{id}/analytics`.

Коммиты-вехи: каркас/инфра -> FE (все 20 экранов) -> BE (все 14 модулей). Последние: `9b74dfb` FE chat/admin-analytics/policy, `8bab463` superadmin.

---

## 1. Спринт 0 - фундамент ✅

- [x] Каркас backend (15 модулей, слоистая структура, common/infrastructure/middleware)
- [x] Каркас frontend (Vite+React+TS+Tailwind, layouts/contexts/ui, tokens.css)
- [x] Дизайн-система `design/app/` (23 экрана + foundation/base.css), 0 em-dash
- [x] Инфра: compose dev/prod/debug, nginx, monitoring, Makefile, CI (`.github/workflows`)
- [x] Контракты API `docs/api/*.md` (15 файлов)
- [x] Адаптерные контракты: `SourceConnector`, `LLMProvider` + реестры

---

## 2. Backend - модули

| Модуль | Статус | Эндпоинты | Заметка |
|---|---|---|---|
| auth | ✅ | 5 | register+модерация / login / refresh(cookie rotation) / logout / me. Argon2, JWT |
| users | ✅ | 3 | me, me/status (поверхность модерации) |
| credentials | ✅ | 5 | CRUD + AES-256-GCM, маска `••••last4`, healthcheck |
| ai | ✅ | 3 | cover-letter, analyze-resume, providers. Адаптеры **реальные**: `openai_compatible` (OpenAI/DeepSeek/Timeweb/custom) + `anthropic` - HTTP-вызовы, stream SSE, healthcheck. Провайдеры: openai, anthropic, deepseek, timeweb, custom (gemini не поддерживается) |
| resumes | ✅ | 6 | CRUD + soft-delete + analyze (AiTask.RESUME_ANALYZE) |
| sources | ✅ | 2 | hh-коннектор (httpx только в коннекторе), list + search -> VacancyView. hh подключается через ручную вставку токена (OAuth2 не реализован). superjob в credentials отключён (коннектора нет) |
| search | ✅ | 1 | match-score domain (skills/title/exp) + сортировка, через SourceConnector (DIP) |
| applications | ✅ | 5 | отклик из vacancy+resume, воронка §9.2, transition-правила в domain, summary |
| autopilot | ✅ | 3 | settings + preview/draft/send run: persisted config, SearchService, ApplicationsService.apply(auto_apply=true), daily limit, duplicate guard |
| analytics | ✅ | 4 | funnel, overview KPI, **timeseries** (by-day sent/replied, last 30d), **by-platform** (reply_rate per source). Application.source сохраняется при apply (migration 0013) |
| notifications | ✅ | 4 + WS | модель + ConnectionManager (WS) + EmailSender (адаптер); notify() для других модулей |
| chat | ✅ | 5 | AI-ассистент: conversations + messages, assistant.py (AiTask.CHAT_ASSISTANT) |
| interview | ✅ | 4 | AI-подготовка: generator (AiTask.INTERVIEW_PREP), persisted сессии, feedback |
| compliance | ✅ | 4 | 152-ФЗ consent (grant/revoke + правила) + append-only audit + record_event() |
| superadmin | ✅ | 5 | role-gated модерация (approve/block/unblock) + platform overview; аудит через compliance |
| hh_web | 🟡 | 5 | реверс-инжиниренный веб-API hh.ru (не официальный OAuth) - см. `docs/research/hh_web_api.md`. Сессия импортируется из вставленного curl (cookie-jar, credential provider=`hh_web`, auth_type=`hh_cookie_session`), дальше: список чатов/сообщения/отправка сообщения (chatik.hh.ru) + отклик с сопроводительным через `applicant/vacancy_response/popup`. Проверено вживую на реальном аккаунте (chats/messages). Открытый риск: анти-бот hh.ru при частых запросах; детект формы доп. вопросов при отклике - best-effort, не подтверждён реальным примером |

**Интеграционные швы:**
- [x] `applications.apply` <-> `compliance` + `ai.cover_letter` + `sources.apply` + `notifications.notify`: сквозной `POST /applications/apply` через 5 DIP-протоколов, один UoW (consent-гейт -> письмо -> отправка -> воронка draft->sent -> notify+audit пост-коммит). `external_ref` источника пишется в строку.
- [x] `search` <-> source-credential: search резолвит токен владельца через `resolve_source_credential` и передаёт его в `connector.search` (None = анонимно для публичных листингов).
- [x] `autopilot` <-> `search` + `applications.apply`: экран авто-откликов переведён с localStorage/mock-run на реальные `GET/PATCH /autopilot/settings` и `POST /autopilot/run` (preview/draft/send). Send использует существующий apply pipeline с `auto_apply=true`; draft создаёт реальные Application draft; есть daily limit и duplicate guard.
- [ ] Прод-секрет: JWT/`SECRET_ENCRYPTION_KEY` >=32 байт в ENV (сейчас dev-дефолт 20 байт, тесты варнят).
- [ ] Frontend: live-WS подписка на `/notifications/ws` (сейчас список по REST).
- [x] **Связка бек<->фронт (de-mock, 2 волны суб-агентов):** прежний фронт был написан под выдуманный `docs/api/*.md` (неверные url/camelCase) - перенаведён на реальный контракт (`frontend/API_CONTRACT.md`, снят с живого OpenAPI). 16 экранов рендерят реальные данные с честными empty-state; MOCK-MOCK остался только там где нет эндпоинта (timeseries/by-platform графики, autopilot, generic admin tables).
- [x] **Auth-фундамент:** `AuthContext` бутстрапит сессию через `GET /auth/me` на маунте; гвард роутов в `AppLayout`; пофикшен контракт логина (вложенный `user`, snake_case `display_name`); реальный юзер в сайдбаре.
- [x] **Refresh-интерсептор:** очередь 401-waiter'ов при провале refresh не реджектилась (висла вечно) - под StrictMode двойной бутстрап вешал все гварженные роуты в blank. Пофикшено (`core/client.ts`).
- [x] **Лендинг:** изометрическая сцена не появлялась - `overflow-x:hidden` на `.iso-landing` делал её scroll-контейнером и ломал `position:sticky`; заменено на `overflow-x:clip`.
- [x] **E2E (Playwright):** landing-сцена (регресс), auth-флоу, all-routes smoke (нет утечки "MOCK"). 7/7 зелёные на живом docker-стеке.
- [x] **LLM адаптеры реальные:** `openai_compatible` + `anthropic` - полноценные HTTP-вызовы (complete/stream/healthcheck), были NotImplementedError-стабами. Unit-тесты через httpx MockTransport.
- [x] **hh manual-token onboarding:** коннектор принимает вставленный токен (OAuth2-флоу не реализован), SourcesPage обновлён. Убраны недоступные варианты: gemini из AI-провайдеров, superjob из credentials.

---

## 3. Frontend - экраны (дизайн `design/app/*.html` = источник правды)

| Экран | Файл | Статус | Заметка |
|---|---|---|---|
| Auth | AuthPage | ✅ | 1:1, проводка к auth API |
| Dashboard | DashboardPage | ✅ | KPI, MOCK-MOCK где нет эндпоинта |
| Sources | SourcesPage | ✅ | подключение ключей/источников |
| Autopilot | AutopilotPage | ✅ | реальный backend settings/run; preview/draft/send |
| Search | SearchPage | ✅ | поиск + match-score бейджи |
| Vacancy | VacancyPage | ✅ | деталь + разбор матча |
| Admin: Moderation | AdminModerationPage | ✅ | очередь модерации |
| Admin: Tables | AdminTablesPage | ✅ | таблицы сущностей |
| Admin: Security | AdminSecurityPage | ✅ | аудит/безопасность |
| Admin: User | AdminUserPage | ✅ | карточка пользователя |
| Resumes | ResumesPage | ✅ | список/создание/правка/удаление + set-default + AI-анализ (`/resumes`) |
| Application | ApplicationPage | ✅ | деталь отклика + стадия + переходы (`/applications/{id}` + transition) |
| Funnel | FunnelPage | ✅ | KPI конверсий + канбан по стадиям + list-view |
| Notifications | NotificationsPage | ✅ | список + unread + mark-read (бэк готов; live-WS hook TODO) |
| Settings | SettingsPage | ✅ | профиль, тема, AI-провайдеры (через credentials) |
| Interview | InterviewPage | ✅ | подготовка к интервью + Q&A + feedback |
| Chat | ChatPage | ✅ | ассистент-чат на реальном /chat API |
| Analytics | AnalyticsPage | ✅ | KPI + воронка + timeseries-тренд + by-platform. 0 MOCK-MOCK |
| Admin: Analytics | AdminAnalyticsPage | ✅ | KPI + табы + очередь модерации (MOCK-MOCK до admin-analytics API) |
| Policy | PolicyPage | ✅ | политика 152-ФЗ + consent/export/erase на compliance API |

> Экраны со статусом ⬜ существуют как файлы-заглушки из каркаса - их нужно
> реализовать 1:1 по дизайну, на примитивах base.css, с маркерами MOCK-MOCK (§23).

---

## 4. Инфра / DevOps ✅

- [x] docker-compose dev/prod/debug (8 сервисов), валидируется
- [x] nginx (api/security/grafana), monitoring (prometheus + grafana provisioning)
- [x] Makefile (CRM_AI-стиль), CI (ruff + pytest + tsc + build)
- [ ] Grafana-дашборды наполнить реальными метриками приложения
- [ ] Прод-секреты через `*_FILE` / ENV (мастер-ключ, JWT)

---

## 5. Сквозные правила (для всех агентов - НЕ нарушать)

- CONVENTIONS.md = закон: слои routes->service->domain->repository->models; ApiResponse[T]; типизированные исключения; UoW; файл <300 / функция <50; адаптеры (OCP); DRY.
- Тесты сценарные на реальной Postgres; domain - юнит-тесты с ветками.
- Фронт: `any` запрещён; MOCK-MOCK на все выдуманные данные (§23); десктоп/мобайл - разные слои; иконки Phosphor.
- **ZERO em-dash** (— / –) везде. Проверка: `grep -rn $'—\|–'`, фикс: `perl -CSD -i -pe 's/\x{2014}/-/g; s/\x{2013}/-/g;'`.
- **Фронт: распаковывать конверт `ApiResponse<T>`.** Хуки возвращают `ApiResponse<T>` (`{ok,data,error,meta}`), данные лежат в `.data` (массив/объект - в `resp?.data`, не в `resp`). `tsc --noEmit` это пропускает, а `npm run build` (строже) валит - поэтому ВСЕГДА гонять `npm run build`, не только tsc.
- Иконки Phosphor: проверять имя реального экспорта (напр. `Checks`, не выдуманный `CheckChecks`) - иначе build падает.
- После работы: обновить этот PROGRESS.md (делает оркестратор централизованно, чтобы агенты не клобберили файл).

---

## 6. План волн

- [x] Волна A: DevOps-1 (инфра) + BE-1 (auth+credentials) + FE-1 (Auth/Dashboard/Sources)
- [x] Волна B: BE-2 (resumes+applications) + FE-2 (admin-экраны+UI-kit)
- [x] Волна C: BE-1 (ai+sources) + BE-2 (search+analytics) + FE-1 (autopilot/search/vacancy)
- [x] Волна D: FE (Resumes/Application/Funnel) + BE (notifications + interview реальные)
- [x] Волна E: FE (Notifications/Settings/Interview/Analytics) + BE (chat + compliance реальные)
- [x] Волна F: FE (Chat/AdminAnalytics/Policy) + BE (superadmin) -> ВСЕ экраны и модули готовы
- [ ] Волна G: интеграционные швы (сквозной сценарий поиск->письмо->отклик->воронка), live-WS на фронте, прод-харднинг секретов, чистка MOCK-MOCK
