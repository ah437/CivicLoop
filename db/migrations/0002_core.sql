-- The request, its work orders and its history.
CREATE SCHEMA core;

CREATE SEQUENCE core.reference_seq START 1001;
CREATE FUNCTION core.next_reference() RETURNS text LANGUAGE sql AS
$$ SELECT 'CL-' || to_char(now(), 'YYYY') || '-' || lpad(nextval('core.reference_seq')::text, 6, '0') $$;

CREATE TABLE core.request (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    reference       text NOT NULL UNIQUE DEFAULT core.next_reference(),
    request_type    text NOT NULL REFERENCES ref.request_type,
    division        text NOT NULL REFERENCES ref.division,
    location_key    text NOT NULL CHECK (length(location_key) BETWEEN 3 AND 60),
    status          text NOT NULL DEFAULT 'RECEIVED' REFERENCES ref.status,
    outcome_code    text REFERENCES ref.outcome,
    outcome_note    text CHECK (length(outcome_note) <= 500),
    duplicate_of    uuid REFERENCES core.request,
    needs_review    boolean NOT NULL DEFAULT false,
    crm_case_id     text NOT NULL UNIQUE,
    trace_id        text NOT NULL,
    data_class      text NOT NULL DEFAULT 'SIMULATED' CHECK (data_class = 'SIMULATED'),
    scenario        text,
    demo_run        uuid,
    created_at      timestamptz NOT NULL DEFAULT now(),
    updated_at      timestamptz NOT NULL DEFAULT now(),
    closed_at       timestamptz,
    -- BR-02: closed means there is an outcome, and an outcome means it is closed.
    CONSTRAINT closed_needs_outcome CHECK ((status = 'CLOSED') = (outcome_code IS NOT NULL)),
    CONSTRAINT closed_has_time      CHECK ((status = 'CLOSED') = (closed_at IS NOT NULL)),
    CONSTRAINT linked_needs_parent  CHECK (status <> 'LINKED' OR duplicate_of IS NOT NULL),
    CONSTRAINT not_own_duplicate    CHECK (duplicate_of <> id)
);
CREATE INDEX request_open_by_place ON core.request (request_type, location_key, created_at)
    WHERE status <> 'CLOSED' AND duplicate_of IS NULL;
CREATE INDEX request_children ON core.request (duplicate_of) WHERE duplicate_of IS NOT NULL;
CREATE INDEX request_demo_run ON core.request (demo_run) WHERE demo_run IS NOT NULL;

CREATE FUNCTION core.check_request_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF OLD.status = 'CLOSED' THEN
        RAISE EXCEPTION 'request % is closed and cannot change', OLD.reference USING ERRCODE = 'CL001';
    END IF;
    IF NEW.reference <> OLD.reference OR NEW.crm_case_id <> OLD.crm_case_id THEN
        RAISE EXCEPTION 'the reference number and case never change' USING ERRCODE = 'CL002';
    END IF;
    IF NEW.status <> OLD.status AND NOT EXISTS (
        SELECT 1 FROM ref.status_transition WHERE from_status = OLD.status AND to_status = NEW.status) THEN
        RAISE EXCEPTION 'status cannot go from % to %', OLD.status, NEW.status USING ERRCODE = 'CL003';
    END IF;
    IF NEW.outcome_code IS NOT NULL AND coalesce(trim(NEW.outcome_note), '') = ''
       AND (SELECT needs_note FROM ref.outcome WHERE code = NEW.outcome_code) THEN
        RAISE EXCEPTION 'outcome % needs a note', NEW.outcome_code USING ERRCODE = 'CL004';
    END IF;
    NEW.updated_at := now();
    RETURN NEW;
END $$;
CREATE TRIGGER request_change BEFORE UPDATE ON core.request
    FOR EACH ROW EXECUTE FUNCTION core.check_request_change();

-- One request can pass through several work orders, but only one is open.
CREATE TABLE core.work_order (
    id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    request_id     uuid NOT NULL REFERENCES core.request,
    order_no       smallint NOT NULL CHECK (order_no > 0),
    division       text NOT NULL REFERENCES ref.division,
    status         text NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN', 'REPLACED', 'DONE')),
    correlation_id text NOT NULL UNIQUE,       -- our key, stored in the other system
    external_id    text,                       -- their key, known once they confirm
    last_sequence  integer NOT NULL DEFAULT 0, -- newest message applied (BR-08)
    created_at     timestamptz NOT NULL DEFAULT now(),
    ended_at       timestamptz,
    UNIQUE (request_id, order_no)
);
CREATE UNIQUE INDEX one_open_order ON core.work_order (request_id) WHERE status = 'OPEN';

-- Append-only history. Ignored messages are kept too, with the reason.
CREATE TABLE core.event (
    id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    request_id    uuid NOT NULL REFERENCES core.request,
    kind          text NOT NULL,
    source        text NOT NULL CHECK (source IN ('CRM', 'WORK', 'CIVICLOOP', 'OPERATOR')),
    applied       boolean NOT NULL,
    from_status   text, to_status   text,
    from_division text, to_division text,
    detail        text NOT NULL,
    message_id    text,
    occurred_at   timestamptz NOT NULL,
    recorded_at   timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX event_by_request ON core.event (request_id, id);

CREATE FUNCTION core.refuse_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION '% is append-only', TG_TABLE_NAME USING ERRCODE = 'CL005'; END $$;
CREATE TRIGGER event_is_history BEFORE UPDATE OR DELETE ON core.event
    FOR EACH ROW EXECUTE FUNCTION core.refuse_change();
