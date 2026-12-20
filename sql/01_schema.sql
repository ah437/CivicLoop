-- LoopCheck starter schema (PostgreSQL).
-- data_class records where each table's content comes from.
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS mart;

CREATE TABLE IF NOT EXISTS raw.service_request (
    snapshot_date date     NOT NULL,
    row_no        integer  NOT NULL,
    created_at    timestamp NOT NULL,
    status        text     NOT NULL,
    postal_fsa    text,
    street_1      text,
    street_2      text,
    ward_name     text,
    ward_no       smallint,
    request_type  text,
    division      text,
    section       text,
    data_class    text NOT NULL DEFAULT 'REAL' CHECK (data_class = 'REAL'),
    PRIMARY KEY (snapshot_date, created_at, row_no)
);

-- What each published status can tell a resident. This grouping is the
-- project's own interpretation, not a City definition.
CREATE TABLE IF NOT EXISTS mart.status_meaning (
    status        text PRIMARY KEY,
    outcome_group text NOT NULL CHECK (outcome_group IN ('resolved', 'open', 'unclear')),
    data_class    text NOT NULL DEFAULT 'PROPOSED'
);
INSERT INTO mart.status_meaning (status, outcome_group) VALUES
    ('Completed', 'resolved'), ('Closed', 'resolved'),
    ('New', 'open'), ('In Progress', 'open'),
    ('Cancelled', 'unclear'), ('Unknown', 'unclear')
ON CONFLICT DO NOTHING;
