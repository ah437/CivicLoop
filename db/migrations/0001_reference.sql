-- Reference data: the PROPOSED rules of the service, kept as data so that the
-- API, the database and the documents all read the same list.
CREATE SCHEMA ref;

CREATE TABLE ref.division (
    code             text PRIMARY KEY,
    name             text NOT NULL,
    resident_name    text NOT NULL,          -- wording shown to residents
    assignment_group text NOT NULL UNIQUE    -- group name in the work-order system
);
INSERT INTO ref.division VALUES
    ('SOLID_WASTE', 'Solid Waste Management Services', 'the waste collection team', 'CivicLoop Solid Waste'),
    ('WATER',       'Toronto Water',                   'the water team',            'CivicLoop Water');

CREATE TABLE ref.request_type (
    code             text PRIMARY KEY,
    name             text NOT NULL,
    default_division text NOT NULL REFERENCES ref.division
);
INSERT INTO ref.request_type VALUES
    ('BIN_NOT_COLLECTED', 'Garbage bin not collected', 'SOLID_WASTE'),
    ('WATER_POOLING',     'Water pooling on the road', 'WATER');

CREATE TABLE ref.status (
    code     text PRIMARY KEY,
    label    text NOT NULL,
    is_final boolean NOT NULL DEFAULT false
);
INSERT INTO ref.status VALUES
    ('RECEIVED',    'Received',    false),
    ('ASSIGNED',    'With a team', false),
    ('IN_PROGRESS', 'In progress', false),
    ('LINKED',      'Linked to an earlier report', false),
    ('CLOSED',      'Closed',      true);

-- BR-01. A status change that is not listed here is refused by a trigger.
CREATE TABLE ref.status_transition (
    from_status text NOT NULL REFERENCES ref.status,
    to_status   text NOT NULL REFERENCES ref.status,
    PRIMARY KEY (from_status, to_status)
);
INSERT INTO ref.status_transition VALUES
    ('RECEIVED', 'ASSIGNED'), ('RECEIVED', 'IN_PROGRESS'), ('RECEIVED', 'LINKED'), ('RECEIVED', 'CLOSED'),
    ('ASSIGNED', 'IN_PROGRESS'), ('ASSIGNED', 'CLOSED'),
    ('IN_PROGRESS', 'ASSIGNED'), ('IN_PROGRESS', 'CLOSED'),
    ('LINKED', 'CLOSED');

-- BR-02 and BR-04. Every closure uses one of these outcomes.
CREATE TABLE ref.outcome (
    code          text PRIMARY KEY,
    family        text NOT NULL CHECK (family IN ('COMPLETED', 'NOT_COMPLETED', 'WITHDRAWN')),
    label         text NOT NULL,
    resident_text text NOT NULL,
    next_step     text NOT NULL,
    needs_note    boolean NOT NULL DEFAULT false,
    sort_order    smallint NOT NULL
);
INSERT INTO ref.outcome VALUES
    ('WORK_DONE', 'COMPLETED', 'Work completed',
     'A crew visited and finished the work.',
     'If the problem is still there, report it again and mention this reference number.', false, 1),
    ('ALREADY_FIXED', 'COMPLETED', 'Already fixed',
     'A crew visited and found the problem had already been fixed.',
     'You do not need to do anything.', false, 2),
    ('NOT_FOUND', 'NOT_COMPLETED', 'Problem not found',
     'A crew visited but could not find the problem. No work was done.',
     'If it is still there, report it again with a nearby address or landmark.', false, 3),
    ('NOT_CITY_PROPERTY', 'NOT_COMPLETED', 'Not on City property',
     'The problem is on private property, so the City cannot do this work.',
     'Contact the property owner or manager.', false, 4),
    ('NEED_MORE_DETAIL', 'NOT_COMPLETED', 'Not enough detail',
     'The team could not act because the report did not say exactly where or what the problem is.',
     'Report it again with the exact location and a short description.', false, 5),
    ('OTHER_REASON', 'NOT_COMPLETED', 'Not done for another reason',
     'The team closed this request without doing the work.',
     'Read the note from the team below.', true, 6),
    ('WITHDRAWN', 'WITHDRAWN', 'Withdrawn',
     'You asked to cancel this request.',
     'You do not need to do anything.', false, 7);

-- Field mapping: how each outside system names our statuses.
CREATE TABLE ref.external_status (
    system         text NOT NULL CHECK (system IN ('CRM', 'WORK')),
    status         text NOT NULL REFERENCES ref.status,
    external_value text NOT NULL,
    PRIMARY KEY (system, status)
);
INSERT INTO ref.external_status VALUES
    ('CRM', 'RECEIVED', 'New'), ('CRM', 'ASSIGNED', 'Assigned'), ('CRM', 'IN_PROGRESS', 'Working'),
    ('CRM', 'LINKED', 'Linked'), ('CRM', 'CLOSED', 'Closed'),
    ('WORK', 'ASSIGNED', '1'), ('WORK', 'IN_PROGRESS', '2'), ('WORK', 'CLOSED', '3');

CREATE TABLE ref.setting (
    name  text PRIMARY KEY,
    value integer NOT NULL,
    note  text NOT NULL
);
INSERT INTO ref.setting VALUES
    ('duplicate_window_days', 14, 'BR-05: reports of the same problem in this window are linked'),
    ('max_reassignments',      2, 'BR-07: after this many moves a supervisor must decide');
