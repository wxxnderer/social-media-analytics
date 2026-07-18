-- ============================================================================
-- analysis.sql — Social Media Content Analytics
-- СУБД: PostgreSQL. Таблица: videos (YouTube Trending, US).
-- Каждый запрос отвечает на отдельный бизнес-вопрос; под ним — краткий вывод.
-- Используются: агрегация и GROUP BY, оконные функции (ROW_NUMBER, RANK,
-- LAG, NTILE, скользящее окно), CTE, обработка NULL и деления на ноль.
-- ============================================================================


-- Q1. Топ-10 видео по просмотрам — какой контент выстреливает сильнее всего?
SELECT title, channel_title, category_name, views
FROM videos
ORDER BY views DESC
LIMIT 10;
-- Вывод: топ занимает один ролик — "Childish Gambino - This Is America"
-- (до 225 млн просмотров), он появляется много раз, т.к. держался в тренде
-- десятки дней. Музыкальные клипы доминируют в абсолютных просмотрах.


-- Q2. Средняя вовлечённость по категориям (GROUP BY + агрегация).
--     HAVING отсекает мелкие категории, где среднее нестабильно.
SELECT category_name,
       ROUND(AVG(engagement_rate)::numeric, 4) AS avg_engagement,
       COUNT(*)                                AS video_count
FROM videos
WHERE engagement_rate IS NOT NULL          -- исключаем видео с 0 просмотров
GROUP BY category_name
HAVING COUNT(*) >= 50
ORDER BY avg_engagement DESC;
-- Вывод: лидер по вовлечённости — Music (0.051), далее Howto & Style (0.051)
-- и Comedy (0.049). Массовая Entertainment (9943 видео) лишь 0.032, а Sports
-- (0.018) и News & Politics (0.019) — в самом низу. Объём ≠ вовлечённость.


-- Q3. Топ-3 видео ВНУТРИ каждой категории (оконная функция ROW_NUMBER).
SELECT category_name, title, channel_title, views
FROM (
    SELECT category_name, title, channel_title, views,
           ROW_NUMBER() OVER (PARTITION BY category_name
                              ORDER BY views DESC) AS rn
    FROM videos
) ranked
WHERE rn <= 3
ORDER BY category_name, views DESC;
-- Вывод: у каждой категории свой "чемпион" — Music ведёт This Is America,
-- Entertainment — YouTube Rewind 2017, Gaming — Clash Royale. ROW_NUMBER
-- корректно берёт топ-3 внутри каждой партиции без смешивания категорий.


-- Q4. Каналы с наибольшим числом трендовых видео (кто в тренде чаще всех).
--     DISTINCT video_id — один видеоролик считаем один раз, даже если он
--     держался в тренде несколько дней.
SELECT channel_title,
       COUNT(DISTINCT video_id) AS trending_videos
FROM videos
GROUP BY channel_title
ORDER BY trending_videos DESC
LIMIT 15;
-- Вывод: чаще всех в тренде — ESPN (84), Ellen Show (74), Jimmy Fallon (72).
-- Это контент-конвейеры (спорт и вечерние шоу): регулярность публикаций даёт
-- присутствие в трендах, а не единичная виральность.


-- Q5. Динамика во времени: сколько видео и просмотров по дням тренда.
SELECT trending_date,
       COUNT(*)   AS videos,
       SUM(views) AS total_views
FROM videos
GROUP BY trending_date
ORDER BY trending_date;
-- Вывод: ровно 200 видео в тренде почти каждый день (фикс-квота площадки), но
-- суммарные просмотры растут с ~185 млн/день (ноя-2017) до 1+ млрд/день
-- (весна-2018) — аудитория и охват топ-контента заметно выросли за период.


-- Q6. Осознанная работа с NULL — важно: IS NULL, а НЕ = NULL.
--     Сравниваем видео без описания и с описанием по средним просмотрам.
SELECT CASE WHEN description IS NULL THEN 'Без описания'
            ELSE 'С описанием' END        AS has_description,
       COUNT(*)                           AS videos,
       ROUND(AVG(views))                  AS avg_views
FROM videos
GROUP BY (description IS NULL);
-- Вывод: 40 330 видео с описанием набирают в среднем 2.37 млн просмотров,
-- а 569 без описания — лишь 1.64 млн (на ~44% меньше). Заполненные метаданные
-- коррелируют с охватом. Важно: фильтр IS NULL, а не = NULL.


-- Q7. Ранжирование каналов по суммарным просмотрам (RANK по агрегату).
--     RANK (а не ROW_NUMBER): одинаковым суммам — одинаковый ранг.
SELECT channel_title,
       SUM(views)                                AS total_views,
       RANK() OVER (ORDER BY SUM(views) DESC)    AS views_rank
FROM videos
GROUP BY channel_title
ORDER BY total_views DESC
LIMIT 20;
-- Вывод: топ по суммарным просмотрам — ChildishGambinoVEVO (3.76 млрд),
-- ibighit/BTS (2.24 млрд), Dude Perfect (1.87 млрд). Абсолютный охват тянут
-- музыкальные VEVO-каналы и киностудии. RANK дал бы одинаковый ранг при
-- равных суммах (в отличие от ROW_NUMBER).


-- Q8. Соотношение лайков к просмотрам (защита от деления на ноль — NULLIF).
--     Фильтр по объёму: только заметные видео (>100k просмотров).
SELECT title, channel_title, views, likes,
       ROUND((likes::numeric / NULLIF(views, 0)) * 100, 2) AS like_ratio_pct
FROM videos
WHERE views > 100000
ORDER BY like_ratio_pct DESC
LIMIT 10;
-- Вывод: самый высокий отклик у музыки и фан-баз — Bruno Mars "Finesse" (29%
-- лайков к просмотрам), BTS/ibighit, Luis Fonsi. У преданной аудитории доля
-- лайков в разы выше обычного. NULLIF(views,0) защищает от деления на ноль.


-- Q9. CTE + сравнение со средним по категории.
--     Какие видео обгоняют средние просмотры своей категории?
WITH category_avg AS (
    SELECT category_name, AVG(views) AS cat_avg_views
    FROM videos
    GROUP BY category_name
)
SELECT v.title, v.category_name, v.views,
       ROUND(c.cat_avg_views)                       AS cat_avg_views,
       ROUND((v.views / c.cat_avg_views)::numeric, 1) AS times_above_avg
FROM videos v
JOIN category_avg c ON v.category_name = c.category_name
WHERE v.views > c.cat_avg_views
ORDER BY times_above_avg DESC
LIMIT 20;
-- Вывод: 20+ видео обгоняют средние просмотры своей категории более чем в 5
-- раз. Рекорд — YouTube Rewind 2017 (×72 к среднему по Entertainment), далее
-- трейлеры Marvel и лайфхаки 5-Minute Crafts. Это выбросы-хиты категорий.


-- Q10. Скорость попадания в тренд: сколько дней от публикации до тренда.
--      Работа с датами + агрегация по категориям.
SELECT category_name,
       ROUND(AVG(trending_date::date - publish_time::date), 1) AS avg_days_to_trend,
       COUNT(*)                                                AS videos
FROM videos
WHERE publish_time IS NOT NULL AND trending_date IS NOT NULL
GROUP BY category_name
HAVING COUNT(*) >= 50
ORDER BY avg_days_to_trend;
-- Вывод: скорость попадания в тренд сильно зависит от темы. Быстрее всех —
-- Nonprofits & Activism (5.2 дня) и Travel (6.7): свежая, событийная повестка.
-- Медленнее всех — Autos (43) и Film & Animation (41): контент "долгоиграющий".


-- Q11. Скользящее среднее суммарных просмотров за 7 дней.
--      Оконная рамка ROWS BETWEEN 6 PRECEDING AND CURRENT ROW поверх агрегата
--      сглаживает дневные колебания и показывает тренд без шума выходных.
SELECT trending_date,
       SUM(views)                                                 AS daily_views,
       ROUND(AVG(SUM(views)) OVER (ORDER BY trending_date
             ROWS BETWEEN 6 PRECEDING AND CURRENT ROW))           AS moving_avg_7d
FROM videos
GROUP BY trending_date
ORDER BY trending_date;
-- Вывод: дневные просмотры скачут, но 7-дневное среднее ровно растёт с
-- ~200 млн (конец 2017) до ~1.03 млрд (июнь 2018) — устойчивый рост охвата
-- трендового контента, а не разовые всплески.


-- Q12. Когорты по месяцу публикации: как перформят видео разных "поколений".
--      DATE_TRUNC группирует по месяцу выхода ролика.
SELECT DATE_TRUNC('month', publish_time)::date AS publish_month,
       COUNT(DISTINCT video_id)                AS videos,
       ROUND(AVG(views))                       AS avg_views,
       ROUND(AVG(engagement_rate)::numeric, 4) AS avg_engagement
FROM videos
WHERE publish_time IS NOT NULL
GROUP BY publish_month
HAVING COUNT(DISTINCT video_id) >= 20
ORDER BY publish_month;
-- Вывод: свежие когорты (май 2018 — 4.9 млн ср. просмотров) заметно обгоняют
-- ранние (ноя 2017 — 1.3 млн). Больше всего видео вышло в янв 2018 (1252), но
-- средние просмотры там ниже; вовлечённость по когортам стабильна (~0.036–0.045).


-- Q13. Максимальный прирост просмотров за сутки внутри одного видео (LAG).
--      LAG берёт просмотры за предыдущий день тренда того же видео.
WITH daily AS (
    SELECT video_id, title, trending_date, views,
           LAG(views) OVER (PARTITION BY video_id
                            ORDER BY trending_date) AS prev_views
    FROM videos
)
SELECT title, trending_date, views, prev_views,
       views - prev_views                                        AS day_gain,
       ROUND((views - prev_views) / NULLIF(prev_views, 0)::numeric * 100, 1) AS pct_gain
FROM daily
WHERE prev_views IS NOT NULL
ORDER BY day_gain DESC
LIMIT 15;
-- Вывод: рекорд суточного прироста — The Weeknd "Call Out My Name" (+52 млн за
-- день), далее Becky G и YouTube Rewind. Такие скачки маркируют момент
-- виральности — полезно для раннего выявления "разгоняющегося" контента.


-- Q14. Концентрация просмотров: разбиваем каналы на квартили (NTILE).
SELECT quartile,
       COUNT(*)                    AS channels,
       ROUND(AVG(total_views))     AS avg_views_per_channel
FROM (
    SELECT channel_title,
           SUM(views)                                      AS total_views,
           NTILE(4) OVER (ORDER BY SUM(views) DESC)         AS quartile
    FROM videos
    GROUP BY channel_title
) t
GROUP BY quartile
ORDER BY quartile;
-- Вывод: сильная концентрация. Верхний квартиль каналов набирает в среднем
-- 164 млн просмотров на канал, нижний — лишь 111 тыс. (в ~1480 раз меньше).
-- Классическое распределение по степенному закону: охват тянет верхушка.
