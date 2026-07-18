# Social Media Content Analytics

**English** · [Русский](README.ru.md) · [中文](README.zh.md)

Analysis of content engagement and growth on the YouTube Trending (US) dataset:
what pushes a video into the trends, which categories and channels drive the
highest engagement, and how views behave over time.

The project covers the full data workflow — from a raw CSV to a dashboard:
cleaning in Python, loading into PostgreSQL, SQL analysis, and visualization.

## Stack

`PostgreSQL` · `Python (pandas, SQLAlchemy)` · `SQL (window functions, CTE)` ·
`matplotlib`

## Data

- **Source:** [Trending YouTube Video Statistics (Kaggle)](https://www.kaggle.com/datasets/datasnaek/youtube-new)
- **Volume:** 40,899 trending records (US region) = 6,351 unique videos.
  Fields: views, likes, dislikes, comments, category, publish and trending
  dates, description, tags.
- **Grain:** one row is a "video × trending day", so a video is counted once
  for every day it stayed in the trends. The number of unique videos
  (`DISTINCT video_id` = 6,351) is smaller than the row count (40,899); in the
  dashboard the video KPI uses `DISTINCTCOUNT`.

### Cleaning (40,949 → 40,899 rows)

- removed 48 fully duplicated rows;
- removed 2 logical "video + trending date" duplicates (kept the latest record);
- parsed `trending_date` (format `YY.DD.MM`) and `publish_time` as dates;
- cast counters to integers;
- kept and flagged 569 videos without a description (used in the analysis);
- for videos with zero views, derived metrics are left as `NULL` so they don't
  distort the averages;
- mapped all 16 category names from `US_category_id.json`;
- added derived metrics `engagement_rate` and `like_ratio_pct`.

## Repository structure

```
social-media-analytics/
├── src/
│   ├── clean_data.py      # cleaning, diagnostics, derived metrics
│   ├── load_to_db.py      # load into PostgreSQL (DB is created automatically)
│   ├── run_analysis.py    # run all SQL queries from analysis.sql
│   └── make_charts.py     # build the dashboard (assets/dashboard.png)
├── sql/
│   └── analysis.sql       # 14 analytical queries with conclusions
├── assets/
│   └── dashboard.png      # dashboard
├── requirements.txt
├── .env.example           # database connection template
├── SETUP.md               # installation and run guide
└── README.md
```

## Run

```bash
# 1. Dependencies
pip install -r requirements.txt

# 2. Data: download the Kaggle dataset and place USvideos.csv
#    and US_category_id.json into data/raw/

# 3. Cleaning -> data/clean/videos_clean.csv
python src/clean_data.py

# 4. Database: copy .env.example to .env and set the password.
#    Load the data (the social_media database is created automatically):
python src/load_to_db.py

# 5. Analysis — in pgAdmin (sql/analysis.sql) or from the console:
python src/run_analysis.py

# 6. Dashboard:
python src/make_charts.py
```

See [SETUP.md](SETUP.md) for detailed instructions.

## Analytics

14 queries in [sql/analysis.sql](sql/analysis.sql), each answering a specific
business question. Techniques used:

- **Aggregation and grouping** — engagement and views by category, trends over
  time, top channels.
- **Window functions** — `ROW_NUMBER` (top-N within a category), `RANK`
  (channel ranking), `LAG` (day-over-day view gain), `NTILE` (channel
  quartiles), moving average (`AVG` with a `ROWS BETWEEN` frame).
- **CTE** — comparing videos against their category average, computing gains.
- **NULL and divide-by-zero handling** — `IS NULL`, `NULLIF`.
- **Cohort analysis** — `DATE_TRUNC` by publish month.

## Key findings

- **Volume ≠ engagement.** The largest category is Entertainment
  (9,943 trending records), but it ranks only 10th by engagement (`0.032`).
  The leader is Music (`0.051`), followed by Howto & Style and Comedy; the
  lowest are Sports (`0.018`) and News & Politics (`0.019`).
- **Reach is highly concentrated.** The top quartile of channels averages
  164M views per channel, the bottom quartile just 111K (~1,480× less).
  Top by total views — ChildishGambinoVEVO (3.76B), BTS/ibighit (2.24B),
  Dude Perfect (1.87B).
- **Content pipelines trend most often, not one-off hits.** The most trending
  videos come from ESPN (84), Ellen Show (74), and Jimmy Fallon (72).
- **Metadata correlates with reach.** Videos with a description average 44%
  more views than those without (2.37M vs 1.64M).
- **Fresh cohorts perform better.** Videos published in spring 2018 average
  4.9M views versus 1.3M for the November 2017 cohort.
- **Time-to-trend depends on the topic.** Fastest to trend are Nonprofits &
  Activism (5.2 days) and Travel (6.7); slowest are Autos (43 days) and
  Film & Animation (40.7).
- **Virality spikes.** The largest single-day gain — The Weeknd's
  "Call Out My Name" (+52M views in a day).

## Dashboard

![Dashboard](assets/dashboard.png)

KPIs (unique videos, total views, average engagement), views and engagement by
category, views over time, and the top-10 channels.
