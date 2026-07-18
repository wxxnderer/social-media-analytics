# Установка и запуск

## Требования

- Python 3.11+
- PostgreSQL 14+ (с pgAdmin)
- Аккаунт Kaggle для скачивания датасета

## 1. Данные

1. Открыть [Trending YouTube Video Statistics](https://www.kaggle.com/datasets/datasnaek/youtube-new)
   на Kaggle и скачать архив.
2. Распаковать и положить в `data/raw/`:
   - `USvideos.csv`
   - `US_category_id.json` (даёт названия категорий вместо числовых id)

## 2. Зависимости

```bash
pip install -r requirements.txt
```

## 3. Очистка данных

```bash
python src/clean_data.py
```

Скрипт выводит сводку по очистке и сохраняет `data/clean/videos_clean.csv`.

## 4. База данных

1. Скопировать `.env.example` в `.env` и указать пароль пользователя
   PostgreSQL:
   ```bash
   cp .env.example .env
   ```
2. Загрузить данные (база `social_media` создаётся автоматически, если её нет):
   ```bash
   python src/load_to_db.py
   ```

## 5. Аналитика

Запросы можно выполнять в pgAdmin (Query Tool, файл `sql/analysis.sql`) или
целиком из консоли:

```bash
python src/run_analysis.py
```

## 6. Дашборд

```bash
python src/make_charts.py
```

Скрипт сохраняет `assets/dashboard.png`.

## Примечания

- `.env` и файлы данных исключены из репозитория через `.gitignore`.
- Если `psql` не находится в консоли, добавить в `PATH` каталог
  `C:\Program Files\PostgreSQL\<версия>\bin` или использовать pgAdmin.
