CREATE TABLE fitting_intakes(code text PRIMARY KEY,rail_code text NOT NULL REFERENCES trainer_rails(code),
    spare_code text NOT NULL REFERENCES spare_stock(code),estimate_id bigint NOT NULL,requested_by text NOT NULL REFERENCES users(username),
    FOREIGN KEY(rail_code,estimate_id) REFERENCES rail_estimates(rail_code,id));
CREATE TABLE actual_fit_checks(code text PRIMARY KEY,intake_code text NOT NULL UNIQUE REFERENCES fitting_intakes(code),
    installed_serial text NOT NULL, trial_mounted boolean NOT NULL, powered_witness boolean NOT NULL,
    measured_load float NOT NULL CHECK(measured_load>0), adapter_ref text,
    recorded_by text NOT NULL REFERENCES users(username), checked_at timestamptz NOT NULL DEFAULT now());
