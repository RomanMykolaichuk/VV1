# VV1 · Thesis V

Локальна платформа оцінювання ефективності ШІ у підготовці військових фахівців оперативного рівня. Джерело «Платформа та план експерименту», §10 технічного завдання. Оригінали документів і таблиць залишено окремо.

## S0

[Словник, матриця H1–H5 і схема](docs/S0.md) · [Макети для відкриття в браузері](web/mock.html) · [Мінімальний маніфест](experiments). Для паспорта виконайте `bash inventory.sh` на цільовому сервері. Матриця очікує затвердження. Запуск серій вимкнено.

## S1 · Ubuntu 24.04, Python 3.12, PostgreSQL 16

У корені репозиторію під звичайним користувачем виконайте наведені команди. Створення ролі потрібне лише за її відсутності. Для наявної інсталяції використайте власні параметри libpq.

```bash
sudo apt install postgresql postgresql-client python3-venv
sudo systemctl enable --now postgresql
sudo -u postgres createuser --createdb "$USER"
export PGDATABASE=vv1
createdb "$PGDATABASE"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python app.py create operator
python app.py grant operator Pilot admin
uvicorn app:app --host 127.0.0.1 --port 8000
```

Відкрийте http://127.0.0.1:8000/ та введіть локальний логін і пароль. Стан БД доступний на /health. У новому терміналі повторіть export і активацію середовища. Для ізольованого вузла заздалегідь завантажте залежності на сумісній машині через pip download -r requirements.txt -d local/wheels, перевірте контрольні суми після перенесення й установіть через pip install --no-index --find-links local/wheels -r requirements.txt.

Ролі admin, designer, researcher, teacher, learner, expert, arbiter, auditor призначає оператор сервера через grant. Перше призначення створює дослідження. revoke має ті самі аргументи. password і disable приймають логін. Технічний профіль відокремлено. На цьому етапі всі бачать власні призначення, адміністратор і аудитор також читають останні 100 подій свого дослідження. Загальні зміни облікових записів містяться в audit_event. Предметні робочі місця належать наступним спринтам.

HTTP Basic призначено для локального доступу. Для віддаленої роботи використовуйте SSH-тунель або HTTPS. Закрийте приватне вікно після роботи. Використовуйте лише відкриті або синтетичні дані.

## Резервування і перевірка

```bash
python check.py
mkdir -p local
bash db.sh backup local/pilot.dump
bash db.sh restore local/pilot.dump vv1_restored
export PGDATABASE=vv1_restored
uvicorn app:app --port 8001
```

Тест сам створює та видаляє дві тимчасові БД. Перевірено на PostgreSQL 16.2 міграцію в обох напрямках, автентифікацію, ізоляцію досліджень, журнал, блокування користувача та повторні перевірки після відновлення. На окремому вузлі встановіть ту саму версію коду й залежностей, підготуйте роль БД, перенесіть архів і суму SHA-256, виконайте restore у нову базу та перевірте вхід. Зберігайте копії зашифрованими поза сервером. Архів охоплює БД S1. Код, системні ролі PostgreSQL і зовнішні файли зберігайте окремо. Відкат до base видаляє таблиці.
