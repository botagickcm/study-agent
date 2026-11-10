# Moodle NU REST API — разведка

Дата разведки: 2026-11-11. Сервер: `moodle.nu.edu.kz`, Moodle **5.1.4** (Build 20260420).
Все примеры ниже обезличены: баллы, имена, id пользователя и ссылки заменены на условные.

## Общее

**Endpoint:** `POST {MOODLE_URL}/webservice/rest/server.php`

**Общие параметры (form-urlencoded):**

| Параметр | Значение |
|---|---|
| `wstoken` | из `MOODLE_TOKEN` (только из env, никогда не логировать) |
| `wsfunction` | имя функции |
| `moodlewsrestformat` | `json` |

**Ошибки** приходят с HTTP 200 и телом `{"exception": "...", "errorcode": "...", "message": "..."}`, поэтому
HTTP-статус проверять недостаточно: нужно смотреть на наличие `errorcode`.

**userid.** В `.env` нет `MOODLE_USER_ID`. Его можно получить из `core_webservice_get_site_info` → `userid` (number).
Эта же функция возвращает список доступных функций токена: все три нужные функции в нём есть
(всего токену доступно 456 функций).

**Сеть и таймауты.**
- Время ответа сильно скачет: от 0,3 с до 30 с на тех же функциях.
- Два запроса подряд зависли на этапе соединения. Нужны и connect timeout, и общий timeout на запрос
  (в Go: `http.Client{Timeout: 60 * time.Second}`), а также повторы с backoff.
- Языковые строки (`action.name` и т.п.) приходят на языке профиля пользователя (сейчас русский).
  Опираться на них в логике нельзя.

**Числовые форматы.** Поля `*formatted` и `grade` в overview — это строки с **запятой** как десятичным разделителем
(`"87,50"`, `"25,00 %"`), иногда с буквенной оценкой. Числа брать только из raw-полей (`graderaw`,
`grademax`, `weightraw`, `rawgrade`).

---

## 1. `gradereport_overview_get_course_grades`

Итоговые оценки по всем курсам пользователя.

**Параметры:**

| Параметр | Обяз. | Описание |
|---|---|---|
| `userid` | нет | по умолчанию текущий пользователь токена |

**Время ответа:** 2,2 с (размер ответа ~1,7 КБ, 32 курса). Одна попытка до этого зависла (см. «Сеть»).

**Пример ответа:**

```json
{
  "grades": [
    { "courseid": 1001, "grade": "-",           "rawgrade": null },
    { "courseid": 1002, "grade": "87,50",       "rawgrade": "87.50000" },
    { "courseid": 1003, "grade": "84,20 (B+)",  "rawgrade": "84.20000" },
    { "courseid": 1004, "grade": "B-",          "rawgrade": "80.10000" }
  ],
  "warnings": []
}
```

**Что заполнено:**

| Поле | Тип | Наблюдения |
|---|---|---|
| `courseid` | number | всегда |
| `grade` | string | `"-"` в 12 из 32 курсов. Форматы: `"87,50"`, `"100,00"`, `"84,20 (B+)"`, `"B+"`; зависит от настроек курса |
| `rawgrade` | string \| null | `null`, если `grade == "-"`. Иначе строка с **точкой** и 5 знаками: `"87.50000"` |
| `rank` | — | в ответе **отсутствует** (ранги на сайте выключены) |

**Чего нет:** названий курсов. Для них нужен отдельный вызов, например `core_enrol_get_users_courses`
(не проверялся в этой разведке).

**Выводы для кода:** парсить `rawgrade` как float из строки; `grade` хранить только как отображаемую строку.

---

## 2. `gradereport_user_get_grade_items`

Детальные элементы оценивания курса (задания, тесты, категории, итог).

**Параметры:**

| Параметр | Обяз. | Описание |
|---|---|---|
| `courseid` | да | id курса |
| `userid` | нет | по умолчанию 0: все пользователи, к которым есть доступ. Передавать свой userid явно |
| `groupid` | нет | — |

**Время ответа** (3 курса): 0,3 с, 0,4 с, 7,6 с. Размер 3–8 КБ.

**Пример ответа:**

```json
{
  "usergrades": [
    {
      "courseid": 1002,
      "courseidnumber": "",
      "userid": 12345,
      "userfullname": "Student Name",
      "useridnumber": "",
      "maxdepth": 2,
      "gradeitems": [
        {
          "id": 501, "itemname": "Assignment 1", "itemtype": "mod", "itemmodule": "assign",
          "iteminstance": 77, "itemnumber": 0, "idnumber": "", "categoryid": 300,
          "outcomeid": null, "scaleid": null, "locked": null, "cmid": 9001,
          "weightraw": 0.25, "weightformatted": "25,00 %",
          "graderaw": 18, "gradedatesubmitted": null, "gradedategraded": 1760000000,
          "gradehiddenbydate": false, "gradeneedsupdate": false, "gradeishidden": false,
          "gradeislocked": null, "gradeisoverridden": null,
          "gradeformatted": "18,00", "grademin": 0, "grademax": 20,
          "rangeformatted": "0&ndash;20", "percentageformatted": "90,00 %",
          "feedback": "", "feedbackformat": 0
        },
        {
          "id": 502, "itemname": "Quiz 1", "itemtype": "mod", "itemmodule": "quiz",
          "graderaw": null, "gradeformatted": "-", "percentageformatted": "-",
          "status": "novalue", "...": "..."
        },
        {
          "id": 500, "itemname": null, "itemtype": "course",
          "graderaw": 87.5, "grademax": 100, "weightraw": 1, "weightformatted": "100,00 %",
          "...": "..."
        }
      ]
    }
  ],
  "warnings": []
}
```

**Типы элементов** (`itemtype`): `mod` (задание/тест/LTI), `manual` (ручная колонка преподавателя),
`category`, `course` (итог по курсу). Встреченные `itemmodule`: `assign`, `quiz`, `lti`.

**Заполненность полей** (сумма по 3 курсам, 27 элементов):

| Поле | Наблюдения |
|---|---|
| `itemname` | `null` у `course` и `category`, у остальных заполнено |
| `graderaw` | number или `null`, если оценки ещё нет |
| `grademax`, `grademin` | всегда number |
| `gradeformatted` | всегда есть; `"-"`, если оценки нет. Может быть буквой (`"B+"`) |
| `weightraw` | number 0..1, **доля внутри родительской категории**, а не всего курса (в курсе с категориями сумма по `mod`+`manual` = 2,5). У `course` = 1 |
| `weightformatted` | `"25,00 %"` |
| `percentageformatted` | `"90,00 %"` или `"-"` |
| `lettergradeformatted` | в одном курсе из трёх: `"B+"` / `"-"` |
| `rangeformatted` | `"0&ndash;20"`: содержит HTML-сущность |
| `feedback` | везде пустая строка |
| `gradedatesubmitted` | чаще `null`, иногда unix-время |
| `gradedategraded` | unix-время или `null` |
| `cmid` | только у `mod`; у `course`/`category`/`manual` поле **отсутствует** |
| `status` | редко; встречено `"novalue"` у элемента без оценки |
| `locked`, `outcomeid`, `scaleid`, `gradeislocked`, `gradeisoverridden` | всегда `null` |
| `gradeishidden`, `gradehiddenbydate` | всегда `false` |

### Приходят ли веса

**Зависит от курса, и `"-"` здесь не встречается: поля либо есть, либо их нет совсем.**

| Курс | weightraw / weightformatted / percentageformatted |
|---|---|
| A (13 элементов, LTI + assign) | есть у 12 из 13 (у одного нет ключей) |
| B (5 элементов, assign + quiz) | **ключей нет ни у одного элемента**, вместо них `lettergradeformatted` |
| C (9 элементов, с категориями и manual) | есть у 8 из 9 |

Набор колонок определяется настройками отчёта «User report» в курсе. Код должен считать эти поля
необязательными (в Go — указатели или `omitempty`-проверка) и уметь посчитать прогресс без весов
(по `graderaw/grademax`).

**Внимание:** в ответе есть `userfullname`; это личные данные, хранить их не нужно.

---

## 3. `core_calendar_get_action_events_by_timesort`

События с действием (дедлайны) в интервале времени.

**Параметры:**

| Параметр | Обяз. | Описание |
|---|---|---|
| `timesortfrom` | нет | unix-время начала |
| `timesortto` | нет | unix-время конца |
| `aftereventid` | нет | пагинация: id последнего события предыдущей страницы |
| `limitnum` | нет | по умолчанию 20, максимум 50 |
| `limittononsuspendedevents` | нет | bool |
| `userid` | нет | — |
| `searchvalue` | нет | — |

Проверено: `timesortfrom=now`, `timesortto=now+30 дней`, `limitnum=50`.

**Время ответа:** 9,8 с. Размер ~43 КБ на **3 события** (~14 КБ на событие: много HTML и вложенный объект курса).

**Пример ответа** (сокращён):

```json
{
  "events": [
    {
      "id": 8000001,
      "name": "Assignment 2 is due",
      "description": "<p>...</p>",
      "descriptionformat": 1,
      "location": "",
      "component": "mod_assign",
      "modulename": "assign",
      "activityname": "Assignment 2",
      "activitystr": "Задание",
      "instance": 78,
      "eventtype": "due",
      "normalisedeventtype": "course",
      "normalisedeventtypetext": "Событие курса",
      "timestart": 1763000000,
      "timeduration": 0,
      "timesort": 1763000000,
      "timeusermidnight": 1762970000,
      "timemodified": 1760000000,
      "visible": 1,
      "overdue": false,
      "purpose": "assessment",
      "categoryid": null, "groupid": null, "userid": null, "repeatid": null, "eventcount": null,
      "groupname": null,
      "isactionevent": true, "iscourseevent": true, "iscategoryevent": false,
      "canedit": false, "candelete": false,
      "formattedtime": "<span class=\"dimmed_text\"><a href=\"...\">...</a></span>",
      "formattedlocation": "",
      "url": "https://moodle.example/mod/assign/view.php?id=9002",
      "viewurl": "...", "editurl": "...", "deleteurl": "...",
      "branded": false,
      "icon": { "key": "monologo", "component": "assign", "alttext": "...", "iconurl": "...", "iconclass": "", "purpose": "" },
      "subscription": { "displayeventsource": false },
      "course": {
        "id": 1002, "fullname": "Course Full Name", "shortname": "CRS 101", "idnumber": "",
        "fullnamedisplay": "...", "summary": "...", "summaryformat": 1,
        "startdate": 1755000000, "enddate": 1765000000,
        "visible": true, "hidden": false, "isfavourite": false,
        "hasprogress": true, "progress": 40,
        "courseimage": "https://moodle.example/...", "viewurl": "...", "coursecategory": "...",
        "showactivitydates": true, "showcompletionconditions": true, "showshortname": false,
        "pdfexportfont": ""
      },
      "action": {
        "name": "Добавить ответ на задание",
        "url": "https://moodle.example/mod/assign/view.php?id=9002&action=editsubmission",
        "itemcount": 1,
        "showitemcount": false,
        "actionable": true
      }
    }
  ],
  "firstid": 8000001,
  "lastid": 8000003
}
```

**Наблюдения** (3 события: 2 `assign`, 1 `forum`):

| Поле | Наблюдения |
|---|---|
| `eventtype` | у всех `"due"` |
| `timesort` | равен `timestart` у всех; `timeduration` = 0 |
| `overdue` | у всех `false` (будущие события) |
| `description` | у 2 событий HTML, у 1 пустая строка |
| `formattedtime` | HTML: для хранения брать `timestart` |
| `action.name` | локализован (`"Добавить ответ на задание"`, `"Просмотр"`), в логике не использовать |
| `action.actionable` | у всех `true` |
| `purpose` | `assessment` (assign), `collaboration` (forum) |
| `course` | полный объект курса; это **единственное место из трёх функций, где есть название курса** (`fullname`, `shortname`) |
| `categoryid`, `groupid`, `userid`, `repeatid`, `eventcount`, `groupname` | `null` |

**Выводы для кода:** пагинировать по `aftereventid = lastid`, пока событий приходит `limitnum`;
хранить только нужное (`id`, `name`, `modulename`, `instance`, `timesort`, `course.id`, `course.fullname`, `url`).

---

## Сводка времени ответа

| Функция | Время | Размер |
|---|---|---|
| `core_webservice_get_site_info` | 30,2 с | 31 КБ |
| `gradereport_overview_get_course_grades` | 2,2 с (после двух зависших попыток) | 1,7 КБ |
| `gradereport_user_get_grade_items` | 0,3 / 0,4 / 7,6 с | 3–8 КБ |
| `core_calendar_get_action_events_by_timesort` | 9,8 с | 43 КБ (3 события) |
