# Social Media Content Analytics（社交媒体内容分析）

[English](README.md) · [Русский](README.ru.md) · **中文**

基于 YouTube Trending（美国区）数据集的内容互动与增长分析：是什么让视频登上
热门榜、哪些类别和频道带来最高互动，以及观看量随时间的变化。

项目覆盖完整的数据流程——从原始 CSV 到仪表板：使用 Python 清洗、导入
PostgreSQL、用 SQL 分析并可视化。

## 技术栈

`PostgreSQL` · `Python (pandas, SQLAlchemy)` · `SQL（窗口函数、CTE）` ·
`matplotlib`

## 数据

- **来源：** [Trending YouTube Video Statistics (Kaggle)](https://www.kaggle.com/datasets/datasnaek/youtube-new)
- **规模：** 40,899 条热门记录（美国区）= 6,351 个独立视频。
  字段：观看量、点赞、点踩、评论、类别、发布与上榜日期、描述、标签。
- **数据粒度：** 每一行是“视频 × 上榜当天”，因此一个视频在榜多少天就被计入
  多少次。独立视频数（`DISTINCT video_id` = 6,351）小于行数（40,899）；
  仪表板中的视频 KPI 使用 `DISTINCTCOUNT` 计算。

### 数据清洗（40,949 → 40,899 行）

- 删除 48 条完全重复的行；
- 删除 2 条“视频 + 上榜日期”的逻辑重复（保留最新记录）；
- 将 `trending_date`（格式 `YY.DD.MM`）与 `publish_time` 解析为日期；
- 将计数字段转换为整数；
- 保留并标记 569 个没有描述的视频（用于分析）；
- 观看量为零的视频，其衍生指标保留为 `NULL`，以免拉偏平均值；
- 从 `US_category_id.json` 映射全部 16 个类别名称；
- 新增衍生指标 `engagement_rate` 与 `like_ratio_pct`。

## 仓库结构

```
social-media-analytics/
├── src/
│   ├── clean_data.py      # 清洗、诊断、衍生指标
│   ├── load_to_db.py      # 导入 PostgreSQL（数据库自动创建）
│   ├── run_analysis.py    # 执行 analysis.sql 中的所有查询
│   └── make_charts.py     # 生成仪表板（assets/dashboard.png）
├── sql/
│   └── analysis.sql       # 14 条带结论的分析查询
├── assets/
│   └── dashboard.png      # 仪表板
├── requirements.txt
├── .env.example           # 数据库连接模板
├── SETUP.md               # 安装与运行说明
└── README.md
```

## 运行

```bash
# 1. 依赖
pip install -r requirements.txt

# 2. 数据：从 Kaggle 下载数据集，将 USvideos.csv
#    和 US_category_id.json 放入 data/raw/

# 3. 清洗 -> data/clean/videos_clean.csv
python src/clean_data.py

# 4. 数据库：将 .env.example 复制为 .env 并填入密码。
#    导入数据（social_media 数据库会自动创建）：
python src/load_to_db.py

# 5. 分析——在 pgAdmin（sql/analysis.sql）或命令行中：
python src/run_analysis.py

# 6. 仪表板：
python src/make_charts.py
```

详细说明见 [SETUP.md](SETUP.md)。

## 分析

[sql/analysis.sql](sql/analysis.sql) 中的 14 条查询，每条回答一个具体的业务
问题。所用技术：

- **聚合与分组** —— 按类别的互动与观看量、随时间的趋势、头部频道。
- **窗口函数** —— `ROW_NUMBER`（类别内 Top-N）、`RANK`（频道排名）、
  `LAG`（观看量的单日增量）、`NTILE`（频道四分位）、移动平均
  （带 `ROWS BETWEEN` 帧的 `AVG`）。
- **CTE** —— 将视频与其类别均值比较、计算增量。
- **NULL 与除零处理** —— `IS NULL`、`NULLIF`。
- **队列分析** —— 按发布月份的 `DATE_TRUNC`。

## 主要结论

- **规模 ≠ 互动。** 最大的类别是 Entertainment（9,943 条热门记录），但互动
  仅排第 10（`0.032`）。第一是 Music（`0.051`），其后是 Howto & Style 与
  Comedy；最低的是 Sports（`0.018`）和 News & Politics（`0.019`）。
- **触达高度集中。** 头部四分位频道平均每个频道 1.64 亿观看，末位四分位仅
  11.1 万（相差约 1,480 倍）。总观看量前列——ChildishGambinoVEVO（37.6 亿）、
  BTS/ibighit（22.4 亿）、Dude Perfect（18.7 亿）。
- **上榜最频繁的是内容流水线，而非一次性爆款。** 上榜视频最多的是
  ESPN（84）、Ellen Show（74）和 Jimmy Fallon（72）。
- **元数据与触达相关。** 有描述的视频平均观看量比没有描述的高 44%
  （237 万对 164 万）。
- **较新的队列表现更好。** 2018 年春季发布的视频平均 490 万观看，而 2017 年
  11 月队列为 130 万。
- **上榜速度取决于主题。** 上榜最快的是 Nonprofits & Activism（5.2 天）与
  Travel（6.7 天）；最慢的是 Autos（43 天）与 Film & Animation（40.7 天）。
- **病毒式激增。** 单日增量最大——The Weeknd 的
  “Call Out My Name”（一天 +5,200 万观看）。

## 仪表板

![Dashboard](assets/dashboard.png)

KPI（独立视频、总观看量、平均互动率）、按类别的观看量与互动率、观看量随时间
变化，以及 Top-10 频道。
