"""
make_charts.py — дашборд Social Media Content Analytics на Python (matplotlib).

Читает data/clean/videos_clean.csv и собирает одностраничный дашборд:
  - 3 KPI-карточки (видео, просмотры, ср. вовлечённость)
  - просмотры по категориям
  - динамика просмотров во времени
  - средняя вовлечённость по категориям
  - топ-10 каналов по числу трендовых видео
Сохраняет assets/dashboard.png (и dashboard.pdf).

Запуск:  python src/make_charts.py
"""

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # без GUI, просто рендер в файл
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.gridspec import GridSpec

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
CLEAN_CSV = ROOT / "data" / "clean" / "videos_clean.csv"
OUT_PNG = ROOT / "assets" / "dashboard.png"
OUT_PDF = ROOT / "assets" / "dashboard.pdf"

# --- Палитра (тёмный фон, акценты в стиле соцсети) ---------------------------
BG = "#0f1117"
PANEL = "#171a23"
INK = "#e8eaf0"
MUTED = "#8b90a0"
ACCENT = "#25f4ee"   # бирюзовый
ACCENT2 = "#fe2c55"  # розово-красный
GRID = "#252a37"


def human(n: float) -> str:
    """1234567 -> '1.2M'."""
    n = float(n)
    for unit, div in (("B", 1e9), ("M", 1e6), ("K", 1e3)):
        if abs(n) >= div:
            return f"{n / div:.1f}{unit}"
    return f"{n:.0f}"


def kpi_card(ax, value: str, label: str, color: str) -> None:
    ax.set_facecolor(PANEL)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks([]); ax.set_yticks([])
    ax.text(0.5, 0.60, value, ha="center", va="center",
            fontsize=30, fontweight="bold", color=color, transform=ax.transAxes)
    ax.text(0.5, 0.22, label, ha="center", va="center",
            fontsize=11, color=MUTED, transform=ax.transAxes)


def style_axes(ax) -> None:
    ax.set_facecolor(PANEL)
    ax.tick_params(colors=MUTED, labelsize=9)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(GRID)


def main() -> None:
    if not CLEAN_CSV.exists():
        raise SystemExit(f"Нет {CLEAN_CSV}. Сначала: python src/clean_data.py")

    df = pd.read_csv(CLEAN_CSV, parse_dates=["trending_date"])

    # --- Агрегаты ---
    total_videos = df["video_id"].nunique()
    total_views = df["views"].sum()
    avg_eng = df["engagement_rate"].mean() * 100

    by_cat_views = (df.groupby("category_name")["views"].sum()
                    .sort_values(ascending=True).tail(10))
    by_cat_eng = (df.groupby("category_name")["engagement_rate"].mean()
                  .mul(100).sort_values(ascending=True).tail(10))
    by_date = df.groupby("trending_date")["views"].sum()
    top_channels = (df.groupby("channel_title")["video_id"].nunique()
                    .sort_values(ascending=True).tail(10))
    # Длинные названия каналов режем, чтобы не налезали на соседний график.
    top_channels.index = [c if len(c) <= 22 else c[:21] + "…"
                          for c in top_channels.index]

    # --- Фигура ---
    plt.rcParams["font.family"] = "DejaVu Sans"
    fig = plt.figure(figsize=(16, 10), facecolor=BG)
    gs = GridSpec(3, 3, figure=fig, height_ratios=[0.7, 1.15, 1.15],
                  hspace=0.45, wspace=0.28,
                  left=0.06, right=0.97, top=0.88, bottom=0.07)

    # Заголовок
    fig.text(0.06, 0.955, "Social Media Content Analytics",
             fontsize=24, fontweight="bold", color=INK)
    fig.text(0.06, 0.915,
             f"YouTube Trending (US) · {total_videos:,} уникальных видео · "
             f"{len(df):,} записей о трендах · "
             f"{by_date.index.min():%b %Y} – {by_date.index.max():%b %Y}",
             fontsize=11, color=MUTED)

    # KPI-карточки
    kpi_card(fig.add_subplot(gs[0, 0]), f"{total_videos:,}", "Уникальных видео", ACCENT)
    kpi_card(fig.add_subplot(gs[0, 1]), human(total_views), "Сумма просмотров", ACCENT2)
    kpi_card(fig.add_subplot(gs[0, 2]), f"{avg_eng:.2f}%", "Ср. вовлечённость", ACCENT)

    # Просмотры по категориям
    ax1 = fig.add_subplot(gs[1, 0:2]); style_axes(ax1)
    ax1.barh(by_cat_views.index, by_cat_views.values, color=ACCENT)
    ax1.set_title("Просмотры по категориям", color=INK, fontsize=13,
                  loc="left", pad=10, fontweight="bold")
    ax1.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: human(x)))
    for i, v in enumerate(by_cat_views.values):
        ax1.text(v, i, " " + human(v), va="center", color=MUTED, fontsize=8)

    # Динамика во времени
    ax2 = fig.add_subplot(gs[1, 2]); style_axes(ax2)
    ax2.plot(by_date.index, by_date.values, color=ACCENT2, linewidth=1.6)
    ax2.fill_between(by_date.index, by_date.values, color=ACCENT2, alpha=0.12)
    ax2.set_title("Динамика просмотров", color=INK, fontsize=13,
                  loc="left", pad=10, fontweight="bold")
    ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: human(x)))
    ax2.tick_params(axis="x", rotation=30)

    # Вовлечённость по категориям
    ax3 = fig.add_subplot(gs[2, 0]); style_axes(ax3)
    ax3.barh(by_cat_eng.index, by_cat_eng.values, color=ACCENT2)
    ax3.set_title("Вовлечённость по категориям, %", color=INK, fontsize=13,
                  loc="left", pad=10, fontweight="bold")

    # Топ-10 каналов
    ax4 = fig.add_subplot(gs[2, 1:3]); style_axes(ax4)
    ax4.barh(top_channels.index, top_channels.values, color=ACCENT)
    ax4.set_title("Топ-10 каналов по числу трендовых видео", color=INK,
                  fontsize=13, loc="left", pad=10, fontweight="bold")
    for i, v in enumerate(top_channels.values):
        ax4.text(v, i, f" {v}", va="center", color=MUTED, fontsize=8)

    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_PNG, dpi=130, facecolor=BG)
    fig.savefig(OUT_PDF, facecolor=BG)
    print(f"Готово: {OUT_PNG}")
    print(f"        {OUT_PDF}")


if __name__ == "__main__":
    main()
