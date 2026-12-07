"""Seed two teacher demo rails and approved fitting residuals."""
from random import Random


def seed(conn):
    conn.execute("INSERT INTO trainer_rails VALUES ('RAIL-RED','revised',36,1,9,8),"
                 "('RAIL-BLUE','classic',36,1,9,7) ON CONFLICT DO NOTHING")
    conn.execute("INSERT INTO spare_stock VALUES ('MOD-NEW','revised',36.2,1.2,9.1,11),"
                 "('MOD-OLD','classic',36.1,1.1,9,10),('MOD-HEAVY','classic',40,3,12,25),"
                 "('MOD-WEAK','revised',36,1,9,4) ON CONFLICT DO NOTHING")
    rng=Random(6811)
    rows=[]
    for index in range(50):
        shift=rng.gauss(0,.22)
        rows.append((f"FIT-{index:03}",shift,rng.gauss(0,.20)+shift*.6,rng.gauss(0,.21)))
    with conn.cursor() as cursor:
        cursor.executemany("INSERT INTO accepted_hole_examples VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",rows)
