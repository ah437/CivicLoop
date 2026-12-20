-- Tidy, read-only views for Power BI. The report never reads base tables, so
-- tables can change without breaking it. Grain is stated on every view.
CREATE SCHEMA report;

-- One row per calendar day.
CREATE VIEW report.dim_date AS
SELECT d::date AS date, extract(year FROM d)::int AS year, extract(month FROM d)::int AS month_no,
       to_char(d, 'Mon YYYY') AS month, to_char(d, 'YYYY-MM') AS month_key,
       date_trunc('week', d)::date AS week_start
FROM generate_series(date '2026-12-01', (current_date + interval '1 month')::date, interval '1 day') d;

-- One row per outside system.
CREATE VIEW report.dim_system AS
SELECT * FROM (VALUES ('CRM', 'Salesforce'), ('WORK', 'ServiceNow')) v(system_key, system);

-- One row per demonstration scenario.
CREATE VIEW report.dim_scenario AS
SELECT * FROM (VALUES ('completed', 'Completed', 1), ('duplicate', 'Duplicate', 2),
    ('wrong-division', 'Wrong division', 3), ('cancelled', 'Cancelled', 4),
    ('system-down', 'System down', 5), ('none', 'Not a demo', 6)) v(scenario_key, scenario, sort_order);

-- One row per outgoing message. Target: sent within 60 seconds.
CREATE VIEW report.fact_message AS
SELECT o.id AS message_id, r.reference, r.trace_id, coalesce(r.scenario, 'none') AS scenario_key,
       o.target AS system_key, o.operation, o.state, o.attempts,
       o.created_at, o.sent_at, o.created_at::date AS date,
       round(extract(epoch FROM o.sent_at - o.created_at)::numeric, 3) AS seconds_to_send,
       (o.state = 'SENT' AND o.sent_at - o.created_at <= interval '60 seconds')::int AS within_target,
       o.last_error
FROM msg.outbox o JOIN core.request r ON r.id = o.request_id;

-- One row per delivery attempt.
CREATE VIEW report.fact_attempt AS
SELECT a.id AS attempt_id, a.outbox_id AS message_id, o.target AS system_key, a.started_at,
       a.started_at::date AS date, a.attempt_no, a.result, coalesce(a.error_kind, 'None') AS error_kind,
       a.http_status, a.duration_ms
FROM msg.delivery_attempt a JOIN msg.outbox o ON o.id = a.outbox_id;

-- One row per request (simulated cases).
CREATE VIEW report.fact_request AS
SELECT r.reference, r.trace_id, coalesce(r.scenario, 'none') AS scenario_key, t.name AS request_type,
       d.name AS division, s.label AS status, coalesce(oc.label, 'Still open') AS outcome,
       coalesce(oc.family, 'OPEN') AS outcome_family, r.created_at, r.created_at::date AS date, r.closed_at,
       (SELECT count(*) - 1 FROM core.work_order w WHERE w.request_id = r.id AND r.duplicate_of IS NULL)::int AS handovers,
       (r.duplicate_of IS NOT NULL)::int AS is_linked, r.needs_review::int AS needs_review,
       (SELECT count(*) FROM msg.inbox i WHERE i.request_id = r.id AND i.result = 'REJECTED')::int AS refused_updates,
       (SELECT count(*) FROM core.event e WHERE e.request_id = r.id AND NOT e.applied)::int AS late_updates
FROM core.request r
JOIN ref.request_type t ON t.code = r.request_type
JOIN ref.division d ON d.code = r.division
JOIN ref.status s ON s.code = r.status
LEFT JOIN ref.outcome oc ON oc.code = r.outcome_code;

-- One row per step of one request, in order. Feeds the drill-through page.
CREATE VIEW report.fact_step AS
SELECT reference, row_number() OVER (PARTITION BY reference ORDER BY at, kind_order, id) AS step_no,
       at, source, step, result, detail
FROM (
    SELECT r.reference, e.recorded_at AS at, 1 AS kind_order, e.id, e.source, e.kind AS step,
           CASE WHEN e.applied THEN 'Applied' ELSE 'Kept, not applied' END AS result, e.detail
    FROM core.event e JOIN core.request r ON r.id = e.request_id
    UNION ALL
    SELECT r.reference, a.started_at, 2, a.id, 'CIVICLOOP', 'send to ' || o.target || ': ' || o.operation,
           initcap(a.result), 'attempt ' || a.attempt_no || coalesce(', ' || a.error, '')
    FROM msg.delivery_attempt a JOIN msg.outbox o ON o.id = a.outbox_id JOIN core.request r ON r.id = o.request_id
    UNION ALL
    SELECT r.reference, i.received_at, 0, 0, i.source, i.kind, 'Refused', i.reason
    FROM msg.inbox i JOIN core.request r ON r.id = i.request_id WHERE i.result = 'REJECTED'
) x;

-- One row per day and component.
CREATE VIEW report.fact_service_day AS
SELECT checked_at::date AS date, component, count(*) AS checks, count(*) FILTER (WHERE healthy) AS healthy_checks,
       round(avg(latency_ms) FILTER (WHERE healthy), 1) AS average_ms
FROM ops.health_check GROUP BY 1, 2;

-- One row per incident or drill.
CREATE VIEW report.fact_incident AS
SELECT id AS incident_id, title, kind, started_at::date AS date, started_at, detected_at, resolved_at,
       round(extract(epoch FROM detected_at - started_at) / 60.0, 1) AS minutes_to_detect,
       round(extract(epoch FROM resolved_at - started_at) / 60.0, 1) AS minutes_to_resolve, root_cause
FROM ops.incident;

-- One row per case and rule set. Compare rule sets; never report as 311 performance.
CREATE VIEW report.fact_process_case AS
SELECT rule_set, case_no, path, reference_kept::int AS reference_kept, reason_given::int AS reason_given,
       resident_messages, handovers FROM lab.process_case;

-- One row per usability answer. Filter on data_class.
CREATE VIEW report.fact_test_answer AS
SELECT round, participant, scenario AS scenario_key, wording_version, answer, seconds, data_class
FROM product.test_answer;

-- One row per day and event.
CREATE VIEW report.fact_page_count AS SELECT day AS date, event, n FROM product.page_count;

CREATE VIEW report.dim_decision AS SELECT id, decided_on AS date, decision, title, evidence FROM product.decision;
CREATE VIEW report.dim_release  AS SELECT version, released_on AS date, summary FROM product.release;

-- One row per day. The API serves this, so a reviewer needs no database access.
CREATE VIEW report.daily_service AS
SELECT d.date,
       count(m.message_id)::int AS messages,
       count(*) FILTER (WHERE m.state = 'SENT')::int AS sent,
       count(*) FILTER (WHERE m.state = 'PARKED')::int AS parked,
       coalesce(sum(m.within_target), 0)::int AS within_target,
       round(percentile_cont(0.95) WITHIN GROUP (ORDER BY m.seconds_to_send)::numeric, 2) AS p95_seconds,
       (SELECT count(*) FROM report.fact_attempt a WHERE a.date = d.date AND a.result <> 'SENT')::int AS failed_attempts
FROM report.dim_date d LEFT JOIN report.fact_message m ON m.date = d.date
WHERE d.date <= current_date
GROUP BY d.date;
