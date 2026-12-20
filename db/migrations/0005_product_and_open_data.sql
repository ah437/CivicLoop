CREATE SCHEMA product;

CREATE TABLE product.release (
    version     text PRIMARY KEY,
    released_on date NOT NULL,
    summary     text NOT NULL
);
CREATE TABLE product.decision (
    id          text PRIMARY KEY,
    decided_on  date NOT NULL,
    decision    text NOT NULL CHECK (decision IN ('BUILD', 'CHANGE', 'STOP', 'DEFER')),
    title       text NOT NULL,
    evidence    text NOT NULL
);
-- One row per answer in a usability session. SAMPLE rows are invented to show
-- how the report works and must be deleted before real sessions are entered.
CREATE TABLE product.test_answer (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    round           smallint NOT NULL,
    participant     text NOT NULL,               -- a code such as P03, never a name
    scenario        text NOT NULL,
    wording_version text NOT NULL,
    answer          text NOT NULL CHECK (answer IN ('CORRECT', 'UNSURE', 'CONFIDENT_WRONG')),
    seconds         integer CHECK (seconds BETWEEN 0 AND 3600),
    data_class      text NOT NULL CHECK (data_class IN ('REAL', 'SAMPLE')),
    UNIQUE (round, participant, scenario)
);
-- Counts only: no visitor is identified or followed.
CREATE TABLE product.page_count (
    day   date NOT NULL,
    event text NOT NULL CHECK (event IN ('VISIT', 'DEMO_STARTED', 'DEMO_FINISHED',
                                         'VIEW_RESIDENT', 'VIEW_PROCESS', 'VIEW_SYSTEM')),
    n     integer NOT NULL DEFAULT 0,
    PRIMARY KEY (day, event)
);

CREATE SCHEMA opendata;
CREATE TABLE opendata.load (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    city       text NOT NULL CHECK (city IN ('Toronto', 'Vancouver')),
    file_name  text NOT NULL,
    sha256     text NOT NULL,
    row_count  integer NOT NULL,
    rejected   integer NOT NULL,
    provenance text NOT NULL,
    loaded_at  timestamptz NOT NULL DEFAULT now(),
    UNIQUE (city, sha256)
);
CREATE TABLE opendata.outcome_count (
    load_id        bigint NOT NULL REFERENCES opendata.load ON DELETE CASCADE,
    division       text NOT NULL,
    request_type   text NOT NULL,
    status         text NOT NULL,
    closure_reason text NOT NULL DEFAULT '',
    requests       integer NOT NULL CHECK (requests > 0),
    PRIMARY KEY (load_id, division, request_type, status, closure_reason)
);

-- Same invented cases, run through the old and the proposed rules.
CREATE SCHEMA lab;
CREATE TABLE lab.process_case (
    rule_set          text NOT NULL CHECK (rule_set IN ('CURRENT', 'PROPOSED')),
    case_no           integer NOT NULL,
    path              text NOT NULL CHECK (path IN ('STRAIGHT', 'DUPLICATE', 'WRONG_DIVISION', 'CANCELLED')),
    reference_kept    boolean NOT NULL,
    reason_given      boolean NOT NULL,
    resident_messages smallint NOT NULL,
    handovers         smallint NOT NULL,
    PRIMARY KEY (rule_set, case_no)
);
CREATE TABLE lab.delivery_test (
    run_at         timestamptz NOT NULL DEFAULT now(),
    design         text NOT NULL CHECK (design IN ('SIMPLE', 'PLANNED')),
    cases          integer NOT NULL,
    messages       integer NOT NULL,
    wrong_state    integer NOT NULL,
    extra_orders   integer NOT NULL,
    PRIMARY KEY (run_at, design)
);
