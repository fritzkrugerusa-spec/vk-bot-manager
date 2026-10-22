# BlackManager Lite — External MySQL + Render

VK-бот работает через VK Long Poll, хранит данные в MySQL и одновременно
поднимает HTTP health endpoint для Render и внешнего мониторинга.

## Структура

```text
main.py                              запуск бота и health HTTP-сервера
blackmanager/settings.py             единая загрузка и проверка .env
blackmanager/database.py             асинхронный пул MySQL
blackmanager/core.py                 общие функции бота
blackmanager/events.py               события VK и callback-кнопки
blackmanager/chat_handler.py         проверки сообщений и маршрутизация
blackmanager/private_handler.py      меню и ответы в личных сообщениях
blackmanager/commands/user.py        пользовательские команды
blackmanager/commands/moderator.py   команды модератора
blackmanager/commands/senior_moderator.py
blackmanager/commands/administrator.py
blackmanager/commands/senior_administrator.py
blackmanager/commands/owner.py
blackmanager/commands/manager.py
migrate_sqlite_to_mysql.py           однократный перенос database.db
```

## Единственная конфигурация

Скопируйте `.env.example` в `.env`. Для деплоя на Render добавьте те же
переменные в **Environment** сервиса:

```env
BOT_TOKEN=токен_сообщества_vk
MYSQL_PUBLIC_URL=mysql://пользователь:пароль@mysql-хост:3306/база
MYSQL_SSL=false
NICKS_MAX=20
NONICK_MAX=20
INFO_TEXT=Официальные ресурсы проекта пока не настроены.
MYSQL_POOL_MIN_SIZE=1
MYSQL_POOL_MAX_SIZE=5
```

Для FreeDB используйте host, port, user, password и имя базы из Dashboard.
Для Railway берите публичный URL в **MySQL → Connect → Public Network**.
Не используйте на Render адрес `*.railway.internal`: он доступен только
сервисам внутри Railway. Если пароль содержит специальные символы, его нужно
URL-кодировать или копировать готовый URL провайдера целиком.

`.env` и старый `config.json` исключены из Git. Конфигурация приложения
читается только из переменных окружения; `config.json` больше не нужен.

## Внешний MySQL

Укажите публичный URL провайдера в `MYSQL_PUBLIC_URL`. Без CA-файла FreeDB
используйте `MYSQL_SSL=false`; пакет `cryptography` шифрует пароль при
`caching_sha2_password`-аутентификации. Для полноценного TLS загрузите выданный
FreeDB `ca.pem` в Render как Secret File, установите `MYSQL_SSL=true` и задайте
`MYSQL_SSL_CA=/etc/secrets/freedb-ca.pem`.
Не публикуйте URL: в нём находится пароль базы.

## Render без Docker

Создайте **Web Service** из GitHub-репозитория и задайте:

```text
Runtime: Python 3
Build Command: pip install -r requirements.txt
Start Command: python main.py
Health Check Path: /health
```

Версия Python закреплена в `.python-version` на 3.12.8. Файл `render.yaml`
содержит те же настройки для варианта создания сервиса через Blueprint.

В **Environment** добавьте переменные из раздела выше. `PORT` добавлять не
нужно — Render задаёт его автоматически. После запуска адрес
`https://<имя-сервиса>.onrender.com/health` должен вернуть:

```json
{"status": "ok", "service": "blackmanager-lite"}
```

Для внешнего мониторинга используйте этот HTTPS URL. Доступны `/`, `/health`
и `/healthz`.

При запуске бот сразу проверяет подключение к MySQL. Сообщение
`MySQL connection pool is ready` означает успешное соединение; при неверном
URL процесс завершится с точной ошибкой вместо ожидания первой команды VK.

## Перенос старой SQLite базы

Храните резервную копию `database.db`. Один раз запустите локально с
заполненным `.env`:

```bash
python -m pip install -r requirements.txt
python migrate_sqlite_to_mysql.py --sqlite database.db
```

Мигратор переносит все таблицы и строки и останавливается, если целевая
таблица уже содержит данные. Ключ `--replace` удаляет одноимённые таблицы в
MySQL перед переносом, поэтому используйте его только с проверенной резервной
копией:

```bash
python migrate_sqlite_to_mysql.py --sqlite database.db --replace
```

## Локальный запуск

```bash
python -m pip install -r requirements.txt
python main.py
```

Для локальной проверки health endpoint откройте `http://127.0.0.1:10000/health`.

## Первичная настройка беседы

После добавления сообщества беседа регистрируется и синхронизируется
автоматически. Выдайте боту права администратора для полноценной модерации.
Создатель беседы хранится как технический владелец сетки, но автоматически
никакой роли не получает. Роли назначаются администрацией и распространяются
на все беседы одного сервера.

- `/server 92` — привязать беседу к сетке 92 (совместимо с `/setpull 92`);
- `/type adm` — беседа администраторов: приглашать могут модераторы, антифлуд и тишина включены;
- `/type leader` — беседа лидеров: приглашать могут модераторы, антифлуд включён, тишина выключена;
- `/type helper` — беседа помощников: настройки аналогичны `leader`;
- `/type game` — беседа игроков: приглашать могут все, антифлуд включён, тишина выключена;
- `/ssetnick @id123 Ник` — установить ник во всех беседах сетки;
- `/addzamadmin @id123` — назначить заместителя главного администратора;
- `/info` — показать текст из переменной `INFO_TEXT`.

В личных сообщениях кнопка «Начать» открывает меню. Кнопка «Активность бота»
показывает время непрерывной работы, а «Информация о сервере» — содержимое
переменной `INFO_TEXT`. Обе кнопки callback и обновляют текущее сообщение.

## Иерархия ролей

В базе используются уровни `0..6`, которые отображаются как семь рангов:

1. Пользователь (`0`)
2. Модератор (`1`)
3. Следящий администратор (`2`)
4. Заместитель куратора (`3`)
5. Куратор (`4`)
6. Зам. главного администратора (`5`)
7. Главный администратор (`6`)

Назначения: `/addmoder`, `/addspecadm`, `/addzamkur`, `/addkur`,
`/addzamadmin`. Главного администратора может назначить только глобальный
менеджер командой `/addgladmin`; менеджер должен иметь `level = 2` в таблице
`global_managers`.

Сетка объединяет только беседы с одинаковыми владельцем и ID сервера. Это не
позволяет чужой беседе получить данные, просто угадав номер сервера.

## Структура таблиц MySQL

Данные больше не разделяются по таблицам `mutes_1`, `mutes_2`, `bans_1` и т. д.
Используются общие таблицы `mutes`, `bans`, `nicks`, `permissions`, `warns`,
`warnhistory`, `messages`, `punishments` и `banwords`; номер беседы хранится в
поле `chat_id`. Сетевые блокировки `/sban` дополнительно хранятся в таблице
`server_bans` с полем `server_id`.

При первом запуске старая структура переносится автоматически. Каждая таблица
с суффиксом ID копируется в общую таблицу внутри транзакции и удаляется только
после успешного копирования. Выполненные переносы отмечаются в
`schema_migrations`.

## Лицензия

CC BY-NC 4.0. Коммерческое использование запрещено.
