# BlackManager Lite — Railway MySQL + Render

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
MYSQL_PUBLIC_URL=mysql://root:пароль@hostname.proxy.rlwy.net:порт/railway
MYSQL_SSL=false
NICKS_MAX=20
NONICK_MAX=20
MYSQL_POOL_MIN_SIZE=1
MYSQL_POOL_MAX_SIZE=5
```

`MYSQL_PUBLIC_URL` берётся в Railway: **MySQL → Connect → Public Network**.
Не используйте на Render адрес `*.railway.internal`: он доступен только
сервисам внутри Railway. Если пароль в URL содержит специальные символы, URL
из Railway следует копировать целиком, не собирать вручную.

`.env` и старый `config.json` исключены из Git. Конфигурация приложения
читается только из переменных окружения; `config.json` больше не нужен.

## Railway MySQL

1. Создайте проект Railway и добавьте сервис **MySQL**.
2. Откройте MySQL → **Settings/Networking** и включите **Public Network / TCP Proxy**.
3. В **Connect** скопируйте публичный MySQL URL (`MYSQL_PUBLIC_URL`).
4. Не публикуйте этот URL: в нём находится пароль базы.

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

## Лицензия

CC BY-NC 4.0. Коммерческое использование запрещено.
