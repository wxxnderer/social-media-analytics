"""
load_to_db.py — загрузка очищенных данных в PostgreSQL.

Параметры подключения читаются из .env (пароль не хранится в коде).
База social_media создаётся автоматически, если ещё не существует.

Требуется: заполненный .env (см. .env.example) и data/clean/videos_clean.csv.

Запуск:  python src/load_to_db.py
"""

import os
import sys
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
CLEAN_CSV = ROOT / "data" / "clean" / "videos_clean.csv"


def load_env(path: Path) -> dict[str, str]:
    """Мини-парсер .env без внешних зависимостей."""
    env: dict[str, str] = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    # Переменные окружения имеют приоритет над файлом.
    for k in ("DB_USER", "DB_PASSWORD", "DB_HOST", "DB_PORT", "DB_NAME"):
        if os.getenv(k):
            env[k] = os.environ[k]
    return env


def ensure_database(env: dict[str, str]) -> None:
    """Создаёт базу env['DB_NAME'], если её ещё нет.

    Подключаемся к служебной базе 'postgres' и делаем CREATE DATABASE.
    Так не нужно вручную кликать в pgAdmin.
    """
    admin_url = (
        f"postgresql+psycopg2://{env['DB_USER']}:{env['DB_PASSWORD']}"
        f"@{env['DB_HOST']}:{env['DB_PORT']}/postgres"
    )
    admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :n"),
            {"n": env["DB_NAME"]},
        ).scalar()
        if exists:
            print(f"База '{env['DB_NAME']}' уже существует.")
        else:
            # Имя базы нельзя параметризовать -> валидируем вручную.
            name = env["DB_NAME"]
            if not name.replace("_", "").isalnum():
                raise SystemExit(f"Недопустимое имя базы: {name!r}")
            conn.execute(text(f'CREATE DATABASE "{name}"'))
            print(f"База '{name}' создана.")


def main() -> None:
    env = load_env(ROOT / ".env")
    required = ("DB_USER", "DB_PASSWORD", "DB_HOST", "DB_PORT", "DB_NAME")
    missing = [k for k in required if not env.get(k)]
    if missing:
        raise SystemExit(
            f"Не хватает переменных в .env: {', '.join(missing)}.\n"
            "Скопируй .env.example -> .env и заполни."
        )

    if not CLEAN_CSV.exists():
        raise SystemExit(
            f"Нет файла {CLEAN_CSV}. Сначала запусти: python src/clean_data.py"
        )

    ensure_database(env)

    url = (
        f"postgresql+psycopg2://{env['DB_USER']}:{env['DB_PASSWORD']}"
        f"@{env['DB_HOST']}:{env['DB_PORT']}/{env['DB_NAME']}"
    )
    engine = create_engine(url)

    print("Читаю чистый CSV...")
    df = pd.read_csv(CLEAN_CSV, parse_dates=["trending_date", "publish_time"])

    print(f"Загружаю {len(df):,} строк в таблицу 'videos'...")
    df.to_sql("videos", engine, if_exists="replace", index=False, chunksize=5000)

    with engine.connect() as conn:
        n = conn.execute(text("SELECT COUNT(*) FROM videos")).scalar()
    print(f"Готово. В таблице videos: {n:,} строк.")


if __name__ == "__main__":
    main()
