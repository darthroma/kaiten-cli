# Kaiten CLI

Работа с Kaiten из терминала и чата агента:

- Чтение документов базы знаний по ссылке или UUID.
- Создание карточек с описанием, сроком и ответственным.
- Редактирование названия, описания, срока, типа и пользовательских полей.
- Поиск по тексту, участникам, меткам, расположению, срокам и архивному состоянию.
- Просмотр истории, отправка карточек в архив и восстановление из архива.
- Внутренние комментарии с упоминанием коллег и вложениями.
- Загрузка файлов прямо в карточку.
- Поиск людей, назначение ответственных и управление участниками.
- Управление метками, чек-листами, связями и блокировками.
- Перенос между разрешёнными досками, массовые правки и архивация.
- Выгрузка поиска в CSV или JSON, отчёты по просроченным и заблокированным задачам и по ответственным.

## Установка

Нужны [uv](https://docs.astral.sh/uv/getting-started/installation/) и Git.

```sh
uv tool install "git+https://github.com/darthroma/kaiten-cli.git"
kaiten skill install
```

## Подключение Kaiten

Получите API-токен своего аккаунта Kaiten и выполните в терминале:

```sh
kaiten auth login --profile work --tenant company.kaiten.ru
```

Вместо `company.kaiten.ru` укажите домен вашей компании. Токен вводится скрыто.

Откройте новый чат агента и попросите:

> $kaiten-cli Подключи мой Kaiten: профиль work, домен company.kaiten.ru.
> Покажи доступные пространства и помоги выбрать доски для работы.

Агент покажет список и сохранит выбранные вами доски. Если работаете без агента,
используйте [инструкцию настройки](docs/configuration.md#настройка-без-агента).

## Использование в чате

После настройки можно просить агента:

> Создай карточку «Проверить выгрузку» на доске разработки, в колонке «Очередь».

> В этой карточке обнови описание и перенеси срок на 20 октября.

> $kaiten-cli Покажи карточку по этой ссылке: …

> В этой карточке оставь комментарий «Готово» и отметь коллегу @username.

> Прикрепи этот PDF к комментарию «Отчёт готов» и отметь коллегу @username.

> Загрузи этот Excel во вложения карточки.

> Перемести эту карточку в колонку «В работе».

Агент найдёт карточку, выполнит разрешённое действие и проверит результат.

## Чтение документов

```sh
kaiten documents view 'https://company.kaiten.ru/documents/d/a3f7c2d1-84e5-4b2a-9c6f-1d2e3f4a5b6c'
kaiten documents view a3f7c2d1-84e5-4b2a-9c6f-1d2e3f4a5b6c --json
```

Команда выводит заголовок и текст документа. В таблицах ячейки разделены знаком
`|`. На месте изображения видны подпись и ссылка, если она доступна. Для скриптов
`--json` возвращает поля `uid`, `title`, `url` и `text` внутри `data`.
Доступ к документу проверяет Kaiten по правам настроенного аккаунта.

## Использование в терминале

```sh
kaiten cards view 12345 --board 456
kaiten cards view 12345 --board 456 --with-related --json
kaiten cards view 12345 --board 456 --with-links --json
kaiten cards view 12345 --board 456 --with-creator --activity-space 111 --json
kaiten links card 12345 --board 456
kaiten links space 111
kaiten cards search 'Отчёт' --board 456
kaiten cards search --board 456 --responsible 789 --condition active
kaiten cards search --board 456 --board 457 --condition active --created-after 2026-11-24T07:13:35Z --compact --json
kaiten cards audit-relations --board 456 --ancestor-board 458 --creator 789 --activity-space 111 --created-after 2026-11-24T07:13:35Z --json
kaiten cards archive --board 456
kaiten cards update 12345 --board 456 --archive --dry-run
kaiten cards update 12345 --board 456 --archive --authorization direct
kaiten cards update 12345 --board 456 --restore --authorization direct
kaiten cards history 12345 --board 456
kaiten boards info 456
kaiten users find @username
kaiten members assign 12345 @username --board 456 --dry-run
kaiten cards bulk-update 12345 12346 --board 456 --archive --dry-run --json
kaiten cards report --board 456 --kind overdue --json
kaiten cards export --board 456 --condition active > cards.csv
kaiten files upload 12345 --board 456 --file ./report.pdf --authorization direct
```

Замените числа своими ID. Доступные команды — `kaiten --help`.
Для скриптов добавляйте `--json`. В выводе `cards view`, `cards search` и
`cards archive` доступны участники и их роли, сроки, метки и другие поля карточек.

`cards view` показывает прямых родителей (`parents`) и детей (`children`):
ID, название, доску и ссылку. `--with-related` добавляет описание и другие
доступные поля каждой из этих карточек. Откройте нужную связь через
`cards view <ID> --board <board_id>`, чтобы пройти на следующий уровень.
`relations_complete: false` означает, что часть связей недоступна.

`links card` возвращает ссылку вида `https://<tenant>/space/<space_id>/boards/card/<card_id>`.
CLI проверяет текущую доску карточки и её размещение. Если доска есть в нескольких
пространствах, CLI выбирает основное. Если его нельзя определить, выберите пространство
через `--space <ID>`. `links space` проверяет ID и возвращает ссылку на доски этого
пространства. С `--json` берите ссылку из `data.url`.

Флаг `--with-links` добавляет ссылки в `cards view` для карточки, родителей и детей,
а в `cards audit-relations` для карточек отчёта. У карточки без подтверждённого
пространства поле `url` равно `null`, а `link_reason` объясняет причину.

`cards search --compact` возвращает ID, число совпадений и `complete` для
каждой выбранной доски. `--created-after` принимает ISO 8601 с часовым поясом
и включает карточки, созданные строго позже указанного времени. Если запрос
к доске завершился ошибкой, команда возвращает ненулевой код, а результаты по
доскам доступны в `error.details`.

`cards audit-relations` проверяет активные карточки. С `--ancestor-board`
команда ищет предка на одной из указанных досок, включая архивных предков.
`missing_parent` подтверждает пустой список прямых родителей.
`ancestor_found` содержит путь из ID, `ancestor_missing` содержит ID карточек,
на которых цепочки закончились. При неполном чтении или неподтверждённом
создателе строка получает `status: incomplete` и причину. `boards[].count`
показывает число найденных активных карточек до проверки создателя и связей.
`boards[].complete` относится к выборке карточек, а общий `complete` учитывает
и результаты аудита.

`cards view --with-creator` и `cards audit-relations --creator` проверяют
событие создания в журнале пространства. Для `view` пространство можно взять
из ссылки `/space/ID/boards/card/ID`. Передайте `--activity-space` с ID
исходного пространства, если после создания карточку перенесли. `creator_id`
подтверждается только по событию на разрешённой доске. При отсутствии
доступного события `creator_id` равен `null`.

CLI работает в пределах выбранных досок. При архивации из очереди или работы
Kaiten может удалить связи с родительскими и дочерними карточками. Если
предпросмотр показывает этот эффект, для записи требуется `--allow-unlink`.

Примеры команд записи, отчётов и переноса между досками есть в
[справке по работе с карточками](docs/configuration.md#участники-и-поля-карточки).

[Настройки, обновление и автоматизация](docs/configuration.md) ·
[Разработка](CONTRIBUTING.md)
