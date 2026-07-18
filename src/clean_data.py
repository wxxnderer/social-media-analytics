"""
clean_data.py — очистка датасета YouTube Trending (US).

Этапы:
  1. Загрузка сырого CSV (data/raw/USvideos.csv).
  2. Диагностика: размер, типы, пропуски, дубликаты.
  3. Очистка: дубликаты, даты, типы, аномалии.
  4. Производные метрики (engagement_rate, like_ratio_pct).
  5. Названия категорий из US_category_id.json.
  6. Сохранение результата в data/clean/videos_clean.csv.
  7. Сводка по очистке.

Запуск:  python src/clean_data.py
"""

import json
import sys
from pathlib import Path

import pandas as pd

# На Windows консоль по умолчанию не UTF-8 -> русский текст ломается.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# --- Пути (относительно корня проекта) ---------------------------------------
ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = ROOT / "data" / "raw" / "USvideos.csv"
CATEGORY_JSON = ROOT / "data" / "raw" / "US_category_id.json"
CLEAN_CSV = ROOT / "data" / "clean" / "videos_clean.csv"


def load_raw(path: Path) -> pd.DataFrame:
    """Читаем CSV. У YouTube-датасета встречается кодировка latin-1."""
    if not path.exists():
        raise FileNotFoundError(
            f"Не найден файл {path}.\n"
            "Скачай 'Trending YouTube Video Statistics' с Kaggle и положи\n"
            "USvideos.csv (и US_category_id.json) в папку data/raw/."
        )
    try:
        return pd.read_csv(path, encoding="utf-8")
    except UnicodeDecodeError:
        print("  utf-8 не подошёл, читаю как latin-1...")
        return pd.read_csv(path, encoding="latin-1")


def load_category_map(path: Path) -> dict[int, str]:
    """category_id -> человекочитаемое название категории."""
    if not path.exists():
        print("  US_category_id.json не найден — категории останутся числами.")
        return {}
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return {int(item["id"]): item["snippet"]["title"] for item in data["items"]}


def diagnose(df: pd.DataFrame, label: str) -> None:
    """Печать диагностики: размерность, дубликаты, пропуски."""
    print(f"\n===== ДИАГНОСТИКА: {label} =====")
    print(f"Строк x столбцов: {df.shape[0]:,} x {df.shape[1]}")
    print(f"Полных дубликатов строк: {df.duplicated().sum():,}")
    print("\nПропуски по столбцам (топ):")
    nulls = df.isnull().sum()
    print(nulls[nulls > 0].sort_values(ascending=False).to_string() or "  нет пропусков")


def clean(df: pd.DataFrame, category_map: dict[int, str]) -> tuple[pd.DataFrame, dict]:
    """Основная очистка. Возвращает (чистый df, отчёт со счётчиками)."""
    report: dict[str, int] = {}
    report["rows_raw"] = len(df)

    # 1) Полные дубликаты строк.
    dups = int(df.duplicated().sum())
    df = df.drop_duplicates()
    report["full_duplicates_removed"] = dups

    # 2) Смысловой дубликат: одно видео в один и тот же trending_date.
    #    Оставляем последнюю запись (самые свежие счётчики).
    key = [c for c in ("video_id", "trending_date") if c in df.columns]
    if len(key) == 2:
        before = len(df)
        df = df.sort_index().drop_duplicates(subset=key, keep="last")
        report["video_date_duplicates_removed"] = before - len(df)

    # 3) Даты. У этого датасета trending_date в формате YY.DD.MM.
    if "trending_date" in df.columns:
        df["trending_date"] = pd.to_datetime(
            df["trending_date"], format="%y.%d.%m", errors="coerce"
        )
    if "publish_time" in df.columns:
        df["publish_time"] = pd.to_datetime(df["publish_time"], errors="coerce")

    # 4) Числовые счётчики -> int, мусор -> NaN -> 0.
    for col in ("views", "likes", "dislikes", "comment_count"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype("int64")

    # 5) Названия категорий.
    if category_map and "category_id" in df.columns:
        df["category_name"] = (
            df["category_id"].map(category_map).fillna("Unknown")
        )
        report["categories_mapped"] = int(df["category_name"].ne("Unknown").sum())

    # 6) Производные метрики. NULLIF-логика через where, чтобы не делить на 0.
    if {"likes", "comment_count", "views"}.issubset(df.columns):
        safe_views = df["views"].where(df["views"] > 0)
        df["engagement_rate"] = (
            (df["likes"] + df["comment_count"]) / safe_views
        ).round(6)
        df["like_ratio_pct"] = (df["likes"] / safe_views * 100).round(2)
        # У видео с 0 просмотров метрики = NaN (осознанно, не 0).
        report["zero_view_rows"] = int((df["views"] == 0).sum())

    # 7) Флаг "нет описания" — пригодится для SQL-запроса про NULL.
    if "description" in df.columns:
        report["missing_description"] = int(df["description"].isnull().sum())

    report["rows_clean"] = len(df)
    return df, report


def print_story(report: dict) -> None:
    """Сводка по очистке: сколько строк удалено и почему."""
    print("\n===== СВОДКА ПО ОЧИСТКЕ =====")
    print(f"- Исходно строк: {report.get('rows_raw', 0):,}")
    print(f"- Удалено полных дубликатов: {report.get('full_duplicates_removed', 0):,}")
    print(f"- Удалено дублей видео+дата: {report.get('video_date_duplicates_removed', 0):,}")
    print(f"- Видео с 0 просмотров (метрики = NULL): {report.get('zero_view_rows', 0):,}")
    print(f"- Видео без описания: {report.get('missing_description', 0):,}")
    print(f"- Категорий распознано по названию: {report.get('categories_mapped', 0):,}")
    print(f"- Итого чистых строк: {report.get('rows_clean', 0):,}")


def main() -> None:
    print("Загружаю сырые данные...")
    df = load_raw(RAW_CSV)
    category_map = load_category_map(CATEGORY_JSON)

    diagnose(df, "ДО очистки")
    df_clean, report = clean(df, category_map)
    diagnose(df_clean, "ПОСЛЕ очистки")
    print_story(report)

    CLEAN_CSV.parent.mkdir(parents=True, exist_ok=True)
    df_clean.to_csv(CLEAN_CSV, index=False, encoding="utf-8")
    print(f"\nГотово. Чистый файл: {CLEAN_CSV}")


if __name__ == "__main__":
    main()
