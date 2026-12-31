"""Build a provisional product hierarchy from the existing Excel recipe sheet.

The adapter preserves the workbook's indicative/public-source status. It does not
represent a validated manufacturer formulation or create database records.
"""
from __future__ import annotations

from pathlib import Path
from openpyxl import load_workbook

from src.product_hierarchy import HierarchyNode, ProductHierarchy


def build_hierarchy_from_workbook(
    workbook_path: str | Path,
    enterprise_name: str = "Project Enterprise",
    product_name: str = "Cement-Based Tile Adhesive",
) -> ProductHierarchy:
    path = Path(workbook_path)
    if not path.is_file():
        raise FileNotFoundError(path)

    wb = load_workbook(path, data_only=True, read_only=True)
    try:
        if "5_Recipe" not in wb.sheetnames:
            raise ValueError("Workbook is missing the 5_Recipe worksheet.")
        ws = wb["5_Recipe"]
        headers = [ws.cell(6, col).value for col in range(1, 10)]
        recipe_cols = {"Standard": 3, "High adhesion": 4, "C2-type high polymer": 5}
        hierarchy = ProductHierarchy()
        hierarchy.add_node(HierarchyNode("enterprise", "ENTERPRISE", enterprise_name))
        hierarchy.add_node(HierarchyNode("product", "PRODUCT", product_name), "enterprise")
        hierarchy.add_node(HierarchyNode(
            "definition", "PRODUCT_DEFINITION",
            "Indicative tile adhesive product definition",
            {"source_workbook": path.name, "status": "PROVISIONAL"},
        ), "product")
        hierarchy.add_node(HierarchyNode(
            "spec", "PRODUCT_SPECIFICATION",
            "20 kg bag; formulation basis 1,000 kg",
            {"bag_size_kg": 20, "status": "WORKBOOK_DERIVED_NOT_CERTIFIED"},
        ), "definition")

        material_rows = []
        for row in range(7, ws.max_row + 1):
            name = ws.cell(row, 2).value
            if not name or str(name).strip().upper() in {"TOTAL", "CHECK"}:
                continue
            if not isinstance(ws.cell(row, 1).value, (int, float)):
                continue
            material_rows.append((str(name).strip(), row))

        for recipe_name, recipe_col in recipe_cols.items():
            recipe_id = "recipe_" + recipe_name.lower().replace(" ", "_").replace("-", "_")
            hierarchy.add_node(HierarchyNode(
                recipe_id, "RECIPE", recipe_name,
                {"source": "5_Recipe", "status": "INDICATIVE_UNVALIDATED"},
            ), "spec")
            total = 0.0
            for material_name, row in material_rows:
                qty = ws.cell(row, recipe_col).value
                if qty is None:
                    continue
                qty = float(qty)
                total += qty
                mat_id = recipe_id + "_material_" + str(row)
                hierarchy.add_node(HierarchyNode(
                    mat_id, "RAW_MATERIAL", material_name,
                    {"quantity_kg_per_1000kg": qty,
                     "share": qty / 1000.0,
                     "quantity_kg_per_20kg_bag": qty / 50.0,
                     "source_row": row},
                ), recipe_id)
            if abs(total - 1000.0) > 1e-6:
                raise ValueError(f"Recipe {recipe_name} totals {total:g} kg, not 1,000 kg.")
        errors = hierarchy.validate()
        if errors:
            raise ValueError("; ".join(errors))
        return hierarchy
    finally:
        wb.close()
