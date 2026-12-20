-- Inbox and outbox. Both sides of every conversation with another system.
CREATE SCHEMA msg;

CREATE TABLE msg.inbox (
    source      text NOT NULL CHECK (source IN ('CRM', 'WORK')),
    message_id  text NOT NULL,
    kind        text NOT NULL,
    payload     jsonb NOT NULL,
    result      text NOT NULL CHECK (result IN ('APPLIED', 'IGNORED', 'REJECTED')),
    reason      text,
    response    jsonb NOT NULL,
    request_id  uuid REFERENCES core.request,
    repeats     integer NOT NULL DEFAULT 0,
    received_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (source, message_id)           -- BR-08: a repeat cannot be applied twice
);
CREATE INDEX inbox_by_request ON msg.inbox (request_id);

CREATE TABLE msg.outbox (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    request_id      uuid NOT NULL REFERENCES core.request,
    target          text NOT NULL CHECK (target IN ('CRM', 'WORK')),
    operation       text NOT NULL,
    stream_key      text NOT NULL,             -- messages in one stream go out in order
    payload         jsonb NOT NULL,
    state           text NOT NULL DEFAULT 'PENDING' CHECK (state IN ('PENDING', 'SENT', 'PARKED', 'SKIPPED')),
    attempts        integer NOT NULL DEFAULT 0,
    next_attempt_at timestamptz NOT NULL DEFAULT now(),
    last_error      text,
    created_at      timestamptz NOT NULL DEFAULT clock_timestamp(),
    sent_at         timestamptz
);
CREATE INDEX outbox_due     ON msg.outbox (next_attempt_at, id) WHERE state = 'PENDING';
CREATE INDEX outbox_blocked ON msg.outbox (stream_key, id) WHERE state IN ('PENDING', 'PARKED');
CREATE INDEX outbox_by_request ON msg.outbox (request_id);

CREATE TABLE msg.delivery_attempt (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    outbox_id   bigint NOT NULL REFERENCES msg.outbox,
    attempt_no  integer NOT NULL,
    started_at  timestamptz NOT NULL,
    duration_ms integer NOT NULL,
    http_status integer,
    result      text NOT NULL CHECK (result IN ('SENT', 'RETRY', 'PARKED')),
    error_kind  text,
    error       text
);
CREATE INDEX attempt_by_outbox ON msg.delivery_attempt (outbox_id);
CREATE INDEX attempt_by_time   ON msg.delivery_attempt (started_at);

CREATE TABLE msg.reconciliation (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_at      timestamptz NOT NULL DEFAULT now(),
    system      text NOT NULL CHECK (system IN ('CRM', 'WORK')),
    ours        integer NOT NULL,
    theirs      integer NOT NULL,
    matched     integer NOT NULL,
    in_flight   integer NOT NULL,              -- differences explained by unsent messages
    differences jsonb NOT NULL                 -- anything left over is a fault
);
