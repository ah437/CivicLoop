CREATE SCHEMA sec;

CREATE TABLE sec.api_client (
    client_id    text PRIMARY KEY CHECK (client_id ~ '^[a-z0-9-]{3,40}$'),
    description  text NOT NULL,
    secret_hash  text NOT NULL,
    scopes       text[] NOT NULL,
    active       boolean NOT NULL DEFAULT true,
    created_at   timestamptz NOT NULL DEFAULT now(),
    last_used_at timestamptz,
    CONSTRAINT known_scopes CHECK (scopes <@ ARRAY['events:crm', 'events:work', 'requests:read', 'metrics:read'])
);

CREATE TABLE sec.operator (
    username        text PRIMARY KEY CHECK (username ~ '^[a-z0-9._-]{3,40}$'),
    password_hash   text NOT NULL,
    role            text NOT NULL CHECK (role IN ('viewer', 'operator')),
    active          boolean NOT NULL DEFAULT true,
    failed_attempts integer NOT NULL DEFAULT 0,
    locked_until    timestamptz,
    last_login_at   timestamptz
);

CREATE TABLE sec.audit (
    id     bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    at     timestamptz NOT NULL DEFAULT now(),
    actor  text NOT NULL,
    action text NOT NULL,
    target text,
    detail jsonb NOT NULL DEFAULT '{}'
);
CREATE TRIGGER audit_is_history BEFORE UPDATE OR DELETE ON sec.audit
    FOR EACH ROW EXECUTE FUNCTION core.refuse_change();

CREATE SCHEMA ops;
CREATE TABLE ops.health_check (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    checked_at timestamptz NOT NULL DEFAULT now(),
    component  text NOT NULL,
    healthy    boolean NOT NULL,
    latency_ms integer,
    detail     text
);
CREATE INDEX health_by_time ON ops.health_check (checked_at);

CREATE TABLE ops.incident (
    id           integer PRIMARY KEY,
    title        text NOT NULL,
    kind         text NOT NULL CHECK (kind IN ('DRILL', 'REAL')),
    started_at   timestamptz NOT NULL,
    detected_at  timestamptz NOT NULL,
    resolved_at  timestamptz,
    root_cause   text NOT NULL,
    record_path  text NOT NULL
);
CREATE TABLE ops.worker_heartbeat (
    worker_id text PRIMARY KEY,
    seen_at   timestamptz NOT NULL
);
