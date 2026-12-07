CREATE TABLE trainer_rails(code text PRIMARY KEY, revision text NOT NULL CHECK(revision IN ('classic','revised')),
    mounting_pitch float NOT NULL, hole_offset float NOT NULL, depth_mm float NOT NULL, expected_load float NOT NULL);
CREATE TABLE spare_stock(code text PRIMARY KEY, original_revision text NOT NULL CHECK(original_revision IN ('classic','revised')),
    mounting_pitch float NOT NULL, hole_offset float NOT NULL, depth_mm float NOT NULL, rated_load float NOT NULL);
