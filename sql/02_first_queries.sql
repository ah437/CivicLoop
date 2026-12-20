-- 1. Share of requests by outcome group and division, latest snapshot.
WITH latest AS (SELECT max(snapshot_date) AS d FROM raw.service_request)
SELECT r.division, m.outcome_group, count(*) AS requests,
       round(100.0 * count(*) / sum(count(*)) OVER (PARTITION BY r.division), 1) AS pct
FROM raw.service_request r
JOIN latest ON r.snapshot_date = latest.d
LEFT JOIN mart.status_meaning m USING (status)
GROUP BY r.division, m.outcome_group
ORDER BY r.division, m.outcome_group;

-- 2. Share of requests still open, by age in days, latest snapshot.
--    Needs no row matching and works from one file. The median time open is the
--    first age at which the share stays below 50%. This is an ESTIMATE: it
--    assumes requests are handled at a similar pace through the year, and
--    "not open" includes cancelled requests.
--    Test the method on Vancouver's 311 data, which publishes real close dates.
WITH latest AS (SELECT max(snapshot_date) AS d FROM raw.service_request)
SELECT r.request_type,
       (r.snapshot_date - r.created_at::date) / 7 * 7        AS age_days_from,
       count(*)                                              AS requests,
       round(100.0 * avg((m.outcome_group = 'open')::int), 1) AS pct_still_open
FROM raw.service_request r
JOIN latest ON r.snapshot_date = latest.d
JOIN mart.status_meaning m USING (status)
GROUP BY 1, 2
HAVING count(*) >= 30          -- hide ages with too few requests
ORDER BY 1, 2;

-- 3. Statuses this project has not classified yet. Should return no rows.
SELECT r.status, count(*) FROM raw.service_request r
LEFT JOIN mart.status_meaning m USING (status)
WHERE m.status IS NULL GROUP BY r.status;
