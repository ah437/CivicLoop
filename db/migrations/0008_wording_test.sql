-- Wording review: the note is shown above the next step, not below it, and a note alone is not a next step.
UPDATE ref.outcome SET next_step = 'Read the note from the team. If you still need help, contact us and give your reference number.'
WHERE code = 'OTHER_REASON';

-- The online wording test. No name, contact detail or address is stored.
CREATE SEQUENCE product.participant_seq;
CREATE TABLE product.test_participant (
    participant     text PRIMARY KEY,            -- a code such as W0007
    round           smallint NOT NULL,
    wording_version text NOT NULL,
    reported_before boolean,
    seen_before     boolean,                     -- knew the project already, so leave these answers out
    comment         text CHECK (length(comment) <= 500),
    started_at      timestamptz NOT NULL DEFAULT now(),
    finished_at     timestamptz
);
GRANT SELECT, INSERT ON product.test_participant TO cl_app;
GRANT UPDATE (reported_before, seen_before, comment, finished_at) ON product.test_participant TO cl_app;
GRANT INSERT ON product.test_answer TO cl_app;
GRANT USAGE ON SEQUENCE product.participant_seq TO cl_app;

-- Invented SAMPLE rows disappear from the report as soon as there is one real answer.
CREATE OR REPLACE VIEW report.fact_test_answer AS
SELECT a.round, a.participant, a.scenario AS scenario_key, a.wording_version, a.answer, a.seconds, a.data_class
FROM product.test_answer a LEFT JOIN product.test_participant p USING (participant)
WHERE NOT coalesce(p.seen_before, false)
  AND (a.data_class = 'REAL' OR NOT EXISTS (SELECT 1 FROM product.test_answer r WHERE r.data_class = 'REAL'));
