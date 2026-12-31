"""Persistent custom recipe storage in a separate local SQLite database."""
from pathlib import Path
import sqlite3
import json
import math

class RecipeStore:
    def __init__(self, db_path):
        self.path = Path(db_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as con:
            con.execute("""CREATE TABLE IF NOT EXISTS custom_recipes (
                recipe_name TEXT PRIMARY KEY,
                ingredients_json TEXT NOT NULL,
                batch_size_kg REAL NOT NULL DEFAULT 1000,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")

    def save(self, name, ingredients):
        name = str(name).strip()
        if not name:
            raise ValueError("Recipe name is required")
        if not isinstance(ingredients, dict) or not ingredients:
            raise ValueError("Recipe ingredients are required")
        clean = {}
        for material, qty in ingredients.items():
            value = float(qty)
            if not math.isfinite(value) or value < 0:
                raise ValueError("Ingredient quantities must be finite and non-negative")
            clean[str(material)] = value
        total = sum(clean.values())
        if abs(total - 1000.0) > 1e-6:
            raise ValueError("Recipe must total exactly 1,000 kg")
        with sqlite3.connect(self.path) as con:
            con.execute("""INSERT INTO custom_recipes(recipe_name, ingredients_json, batch_size_kg, updated_at)
                VALUES (?, ?, 1000, CURRENT_TIMESTAMP)
                ON CONFLICT(recipe_name) DO UPDATE SET
                ingredients_json=excluded.ingredients_json, batch_size_kg=1000, updated_at=CURRENT_TIMESTAMP""",
                (name, json.dumps(clean, sort_keys=True)))
        return name

    def list_recipes(self):
        with sqlite3.connect(self.path) as con:
            rows = con.execute("SELECT recipe_name, ingredients_json FROM custom_recipes ORDER BY recipe_name").fetchall()
        return {name: json.loads(payload) for name, payload in rows}

    def delete(self, name):
        with sqlite3.connect(self.path) as con:
            cur = con.execute("DELETE FROM custom_recipes WHERE recipe_name=?", (str(name),))
            return cur.rowcount > 0
