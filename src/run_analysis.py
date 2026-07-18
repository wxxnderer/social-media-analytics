"""
run_analysis.py — выполняет запросы из sql/analysis.sql по базе и печатает
результат каждого в консоль.

Запуск:  python src/run_analysis.py
"""

import sys
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine

from load_to_db import load_env  # переиспользуем чтение .env

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
SQL_FILE = ROOT / "sql" / "analysis.sql"


def split_queries(sql_text: str) -> list[tuple[str, str]]:
    """Режем файл на запросы по маркеру '-- Qn.' и достаём заголовок."""
    blocks: list[tuple[str, str]] = []
    current_title, current_lines = None, []
    for line in sql_text.splitlines():
        if line.strip().startswith("-- Q") and "." in line:
            if current_title:
                blocks.append((current_title, "\n".join(current_lines)))
            current_title = line.strip("- ").strip()
            current_lines = []
        elif current_title is not None:
            # Копим только исполняемый SQL; строки-комментарии пропускаем,
            # иначе символ % в тексте вывода pandas примет за плейсхолдер.
            if not line.strip().startswith("--"):
                current_lines.append(line)
    if current_title:
        blocks.append((current_title, "\n".join(current_lines)))
    return blocks


def main() -> None:
    env = load_env(ROOT / ".env")
    url = (
        f"postgresql+psycopg2://{env['DB_USER']}:{env['DB_PASSWORD']}"
        f"@{env['DB_HOST']}:{env['DB_PORT']}/{env['DB_NAME']}"
    )
    engine = create_engine(url)

    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 120)

    for title, query in split_queries(SQL_FILE.read_text(encoding="utf-8")):
        sql = query.strip().rstrip(";").strip()
        if not sql:
            continue
        print("\n" + "=" * 70)
        print(title)
        print("=" * 70)
        try:
            print(pd.read_sql(sql + ";", engine).to_string(index=False))
        except Exception as exc:  # noqa: BLE001
            print(f"[ошибка выполнения] {exc}")


if __name__ == "__main__":
    main()
