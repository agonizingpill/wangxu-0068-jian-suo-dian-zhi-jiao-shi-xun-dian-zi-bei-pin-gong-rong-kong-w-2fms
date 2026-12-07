CREATE TABLE stock_transfers(code text PRIMARY KEY,intake_code text NOT NULL UNIQUE REFERENCES fitting_intakes(code),
    spare_code text NOT NULL UNIQUE REFERENCES spare_stock(code),rail_code text NOT NULL REFERENCES trainer_rails(code),
    witness_code text NOT NULL REFERENCES actual_fit_checks(code),approved_by text NOT NULL REFERENCES users(username),
    issued_at timestamptz NOT NULL DEFAULT now(),proof jsonb NOT NULL);
