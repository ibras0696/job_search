# PROGRESS.md - статус проекта JobPilot

> Единая карта "что готово / что осталось". Источник правды по прогрессу.
> **ПРАВИЛО:** каждый агент и оркестратор ОБЯЗАН обновлять этот файл после
> завершения своей части (поставить статус, дату, краткую заметку). Не
> обновил PROGRESS.md = задача не закрыта.

**Легенда:** ✅ готово и проверено · 🟡 частично / каркас · ⬜ не начато

Последнее обновление: 2026-06-20

---

## 0. Сводка

| Слой | Готово | Осталось |
|---|---|---|
| Инфра / DevOps (Спринт 0) | ✅ | мониторинг-дашборды по факту |
| Backend ядро (auth -> отклик -> аналитика) | ✅ 9 модулей | 5 модулей-заглушек |
| Frontend экраны | 🟡 10 из 20 | 10 экранов |
| Тесты backend | ✅ 86 сценарных/доменных на реальной БД | растёт с модулями |

Коммиты-вехи: `d9c0328` каркас -> `99a24b5` инфра -> `75e25ea`/`796c9d0`/`11172fa` FE -> `87339d7`/`e28ea3a`/`50916ea`/`9004f27` BE.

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
| ai | ✅ | 3 | cover-letter (strong), analyze-resume (DRY -> resumes), providers. LLM за абстракцией |
| resumes | ✅ | 6 | CRUD + soft-delete + analyze (AiTask.RESUME_ANALYZE) |
| sources | ✅ | 2 | hh-коннектор (httpx только в коннекторе), list + search -> VacancyView |
| search | ✅ | 1 | match-score domain (skills/title/exp) + сортировка, через SourceConnector (DIP) |
| applications | ✅ | 5 | отклик из vacancy+resume, воронка §9.2, transition-правила в domain, summary |
| analytics | ✅ | 2 | funnel (counts+conversions), overview KPI; FunnelStage из applications (DRY) |
| notifications | 🟡 | 1 | заглушка. Нужно: WS ConnectionManager + in-app/email доставка, события воронки |
| chat | 🟡 | 1 | заглушка. Нужно: ассистент-чат поверх AI-слоя |
| interview | 🟡 | 1 | заглушка. Нужно: подготовка к интервью (вопросы/ответы через AI) |
| compliance | 🟡 | 1 | заглушка. Нужно: согласие 152-ФЗ, политика, аудит-журнал |
| superadmin | 🟡 | 1 | заглушка. Нужно: модерация пользователей, таблицы сущностей, безопасность |

**Интеграционные швы (TODO, выявлены агентами):**
- [ ] `search` <-> source-credential: search передаёт `credential=None`; `sources/source_credential.py` уже умеет резолвить токен владельца. Связать при подключении OAuth.
- [ ] `applications.apply` <-> `sources.apply` + `ai.cover_letter`: единый сценарий "поиск -> сопроводительное -> отклик -> воронка" сквозным сервисом.
- [ ] Прод-секрет: JWT/`SECRET_ENCRYPTION_KEY` >=32 байт в ENV (сейчас dev-дефолт 20 байт, тесты варнят).

---

## 3. Frontend - экраны (дизайн `design/app/*.html` = источник правды)

| Экран | Файл | Статус | Заметка |
|---|---|---|---|
| Auth | AuthPage | ✅ | 1:1, проводка к auth API |
| Dashboard | DashboardPage | ✅ | KPI, MOCK-MOCK где нет эндпоинта |
| Sources | SourcesPage | ✅ | подключение ключей/источников |
| Autopilot | AutopilotPage | ✅ | статус/конфиг автопилота |
| Search | SearchPage | ✅ | поиск + match-score бейджи |
| Vacancy | VacancyPage | ✅ | деталь + разбор матча |
| Admin: Moderation | AdminModerationPage | ✅ | очередь модерации |
| Admin: Tables | AdminTablesPage | ✅ | таблицы сущностей |
| Admin: Security | AdminSecurityPage | ✅ | аудит/безопасность |
| Admin: User | AdminUserPage | ✅ | карточка пользователя |
| Resumes | ResumesPage | ⬜ | каркас-файл, нужен 1:1 по resumes.html + analyze |
| Application | ApplicationPage | ⬜ | деталь отклика + статус |
| Funnel | FunnelPage | ⬜ | канбан воронки по стадиям |
| Notifications | NotificationsPage | ⬜ | список уведомлений + WS |
| Settings | SettingsPage | ⬜ | профиль, тема, AI-провайдеры |
| Interview | InterviewPage | ⬜ | подготовка к интервью |
| Chat | ChatPage | ⬜ | ассистент-чат |
| Analytics | AnalyticsPage | ⬜ | дашборд аналитики воронки |
| Admin: Analytics | AdminAnalyticsPage | ⬜ | админ-аналитика |
| Policy | PolicyPage | ⬜ | политика/152-ФЗ |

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
- После работы: обновить этот PROGRESS.md.

---

## 6. План волн

- [x] Волна A: DevOps-1 (инфра) + BE-1 (auth+credentials) + FE-1 (Auth/Dashboard/Sources)
- [x] Волна B: BE-2 (resumes+applications) + FE-2 (admin-экраны+UI-kit)
- [x] Волна C: BE-1 (ai+sources) + BE-2 (search+analytics) + FE-1 (autopilot/search/vacancy)
- [ ] Волна D: FE (Resumes/Application/Funnel/Settings) + BE (notifications реальный)
- [ ] Волна E: FE (Chat/Interview/Analytics/Notifications/Policy) + BE (chat/interview/compliance)
- [ ] Волна F: интеграционные швы (сквозной сценарий), superadmin, прод-харднинг
