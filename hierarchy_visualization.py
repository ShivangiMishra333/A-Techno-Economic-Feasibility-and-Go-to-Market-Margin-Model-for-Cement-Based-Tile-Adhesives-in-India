"""Graphviz DOT export and optional Streamlit rendering for product hierarchies."""
from __future__ import annotations

import json
from typing import Any

NODE_STYLES = {
    "ENTERPRISE": ("#1B3947", "#EAF3F7"),
    "PRODUCT": ("#214B62", "#EAF3F7"),
    "PRODUCT_DEFINITION": ("#28536A", "#EAF3F7"),
    "PRODUCT_SPECIFICATION": ("#24564F", "#EAF3F7"),
    "RECIPE": ("#5A482B", "#F6EAD2"),
    "RAW_MATERIAL": ("#263640", "#DCE6EC"),
    "SUPPLIER_OPTION": ("#3D3654", "#EEE8FA"),
}


def _quote(value: Any) -> str:
    """Return a Graphviz-safe quoted string."""
    return json.dumps(str(value), ensure_ascii=False)


def hierarchy_to_dot(hierarchy) -> str:
    """Convert ProductHierarchy to a left-to-right, multi-branch Graphviz graph."""
    errors = hierarchy.validate()
    if errors:
        raise ValueError("Cannot render invalid hierarchy: " + "; ".join(errors))

    lines = [
        "digraph ProductHierarchy {",
        '  graph [rankdir="LR", bgcolor="#0B1218", nodesep="0.42", ranksep="0.8", pad="0.3"];',
        '  node [shape="box", style="rounded,filled", color="#526A79", penwidth="1.1", fontname="Arial", fontsize="10", margin="0.16,0.11"];',
        '  edge [color="#526675", penwidth="1.15", arrowsize="0.7"];',
    ]
    for node_id, node in hierarchy.nodes.items():
        fill, font = NODE_STYLES.get(node.node_type, ("#263640", "#DCE6EC"))
        detail = []
        attrs = node.attributes or {}
        if node.node_type == "RAW_MATERIAL":
            qty = attrs.get("quantity_kg_per_20kg_bag")
            if qty is not None:
                detail.append(f"{float(qty):g} kg / 20 kg bag")
        status = attrs.get("status")
        if status:
            detail.append(str(status).replace("_", " ").title())
        label = node.label + (("\\n" + " | ".join(detail)) if detail else "")
        lines.append(
            f"  {_quote(node_id)} [label={_quote(label)}, fillcolor={_quote(fill)}, "
            f"fontcolor={_quote(font)}, tooltip={_quote(node.node_type)}];"
        )
    for child_id, parent_id in hierarchy.parent.items():
        lines.append(f"  {_quote(parent_id)} -> {_quote(child_id)};")
    lines.append("}")
    return "\n".join(lines)


def render_hierarchy_streamlit(hierarchy, *, key: str = "product_hierarchy") -> None:
    """Render the hierarchy in Streamlit. Import Streamlit only when called."""
    import streamlit as st

    st.subheader("Product and formulation hierarchy")
    st.caption("Workbook-derived structure. Recipe branches remain indicative and unvalidated.")
    st.graphviz_chart(hierarchy_to_dot(hierarchy), width="stretch")
