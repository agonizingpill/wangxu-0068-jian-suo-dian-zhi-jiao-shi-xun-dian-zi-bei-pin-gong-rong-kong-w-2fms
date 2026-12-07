CREATE TABLE accepted_hole_examples(code text PRIMARY KEY,pitch_error float NOT NULL,offset_error float NOT NULL, depth_error float NOT NULL);
CREATE TABLE rail_estimates(id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,rail_code text NOT NULL REFERENCES trainer_rails(code),
    candidates jsonb NOT NULL,training_digest text NOT NULL CHECK(length(training_digest)=64),covariance jsonb NOT NULL,
    UNIQUE(rail_code,id));
