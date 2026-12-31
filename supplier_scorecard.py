"""Persistent eight-factor supplier scorecard, stored separately from source supplier data."""
from pathlib import Path
import sqlite3
import math

FACTORS = {
    "landed_cost": 0.25,
    "quality": 0.20,
    "moq": 0.10,
    "availability": 0.10,
    "delivery": 0.15,
    "reliability": 0.10,
    "payment_terms": 0.05,
    "location": 0.05,
}
FACTOR_LABELS = {
    "landed_cost": "Landed Cost",
    "quality": "Quality",
    "moq": "MOQ",
    "availability": "Availability",
    "delivery": "Delivery",
    "reliability": "Reliability",
    "payment_terms": "Payment Terms",
    "location": "Location",
}

class SupplierScoreStore:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as con:
            con.execute("""CREATE TABLE IF NOT EXISTS supplier_scores_v2(
                supplier_name TEXT NOT NULL, material_name TEXT NOT NULL,
                landed_cost REAL NOT NULL, quality REAL NOT NULL, moq REAL NOT NULL,
                availability REAL NOT NULL, delivery REAL NOT NULL, reliability REAL NOT NULL,
                payment_terms REAL NOT NULL, location REAL NOT NULL,
                notes TEXT DEFAULT '', updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(supplier_name, material_name))""")

    @staticmethod
    def calculate(scores):
        if set(scores) != set(FACTORS):
            raise ValueError("All eight supplier evaluation factors are required")
        vals = {k: float(scores[k]) for k in FACTORS}
        if any(not math.isfinite(v) or v < 1 or v > 5 for v in vals.values()):
            raise ValueError("Scores must be finite numbers between 1 and 5")
        return round(sum(vals[k] * FACTORS[k] for k in FACTORS), 2)

    def save(self, supplier_name, material_name, scores, notes=""):
        supplier_name, material_name = str(supplier_name).strip(), str(material_name).strip()
        if not supplier_name or not material_name:
            raise ValueError("Supplier and material are required")
        weighted = self.calculate(scores)
        cols = list(FACTORS)
        vals = [supplier_name, material_name, *[float(scores[k]) for k in cols], str(notes)]
        sql_cols = ",".join(["supplier_name","material_name",*cols,"notes"])
        placeholders = ",".join(["?"] * len(vals))
        updates = ",".join([f"{c}=excluded.{c}" for c in [*cols,"notes"]])
        with sqlite3.connect(self.path) as con:
            con.execute(f"""INSERT INTO supplier_scores_v2({sql_cols},updated_at)
                VALUES ({placeholders},CURRENT_TIMESTAMP)
                ON CONFLICT(supplier_name,material_name) DO UPDATE SET
                {updates},updated_at=CURRENT_TIMESTAMP""", vals)
        return weighted

    def list_scores(self):
        with sqlite3.connect(self.path) as con:
            con.row_factory = sqlite3.Row
            rows = con.execute("SELECT * FROM supplier_scores_v2 ORDER BY supplier_name,material_name").fetchall()
        out=[]
        for row in rows:
            d=dict(row)
            d["weighted_score"] = self.calculate({k:d[k] for k in FACTORS})
            d["rating_out_of_100"] = round(d["weighted_score"]*20,1)
            out.append(d)
        return out

    def delete(self, supplier_name, material_name=None):
        with sqlite3.connect(self.path) as con:
            if material_name is None:
                cur=con.execute("DELETE FROM supplier_scores_v2 WHERE supplier_name=?",(supplier_name,))
            else:
                cur=con.execute("DELETE FROM supplier_scores_v2 WHERE supplier_name=? AND material_name=?",(supplier_name,material_name))
            return cur.rowcount > 0
