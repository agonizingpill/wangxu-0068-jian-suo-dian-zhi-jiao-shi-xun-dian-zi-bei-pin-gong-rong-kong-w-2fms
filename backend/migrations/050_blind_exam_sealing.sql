CREATE TABLE exam_sittings(
    code text PRIMARY KEY,
    rail_code text NOT NULL REFERENCES trainer_rails(code),
    estimate_id bigint NOT NULL,
    papers jsonb NOT NULL,
    lectured jsonb NOT NULL DEFAULT '[]'::jsonb,
    critical_count integer NOT NULL,
    imbalance float NOT NULL,
    sealed_by text NOT NULL REFERENCES users(username),
    sealed_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY(rail_code,estimate_id) REFERENCES rail_estimates(rail_code,id),
    UNIQUE(rail_code,estimate_id)
);
CREATE TABLE lectured_samples(
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    rail_code text NOT NULL REFERENCES trainer_rails(code),
    spare_code text NOT NULL REFERENCES spare_stock(code),
    sitting_code text REFERENCES exam_sittings(code),
    recorded_by text NOT NULL REFERENCES users(username),
    recorded_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE(rail_code,spare_code)
);
CREATE INDEX lectured_samples_sitting ON lectured_samples(sitting_code);
