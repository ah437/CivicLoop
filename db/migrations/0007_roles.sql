-- Least access. Login users are created at setup and join one of these groups.
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cl_app')    THEN CREATE ROLE cl_app NOLOGIN;    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cl_report') THEN CREATE ROLE cl_report NOLOGIN; END IF;
END $$;

GRANT USAGE ON SCHEMA ref, core, msg, sec, ops, product, opendata, lab, report TO cl_app;
GRANT SELECT ON ALL TABLES IN SCHEMA ref, core, msg, sec, ops, product, opendata, lab, report TO cl_app;
GRANT INSERT, UPDATE ON core.request, core.work_order, msg.inbox, msg.outbox, ops.worker_heartbeat,
                        product.page_count TO cl_app;
GRANT INSERT ON core.event, msg.delivery_attempt, msg.reconciliation, sec.audit, ops.health_check,
                lab.delivery_test, lab.process_case TO cl_app;
GRANT UPDATE (last_used_at) ON sec.api_client TO cl_app;
GRANT UPDATE (failed_attempts, locked_until, last_login_at) ON sec.operator TO cl_app;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA core, msg, sec, ops TO cl_app;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA core TO cl_app;

-- Power BI reads the reporting views and nothing else.
GRANT USAGE ON SCHEMA report TO cl_report;
GRANT SELECT ON ALL TABLES IN SCHEMA report TO cl_report;
