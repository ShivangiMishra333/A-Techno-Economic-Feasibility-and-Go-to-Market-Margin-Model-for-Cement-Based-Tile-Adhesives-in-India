"""Validated multi-branch product hierarchy primitives.

Standalone prototype only. It does not alter the existing SQLite database.
"""
from __future__ import annotations
from dataclasses import dataclass, field

ALLOWED_NODE_TYPES = {
    "ENTERPRISE", "PRODUCT", "PRODUCT_DEFINITION", "PRODUCT_SPECIFICATION",
    "RECIPE", "RAW_MATERIAL", "SUPPLIER_OPTION",
}

@dataclass(frozen=True)
class HierarchyNode:
    node_id: str
    node_type: str
    label: str
    attributes: dict[str, object] = field(default_factory=dict)

@dataclass
class ProductHierarchy:
    nodes: dict[str, HierarchyNode] = field(default_factory=dict)
    children: dict[str, list[str]] = field(default_factory=dict)
    parent: dict[str, str] = field(default_factory=dict)

    def add_node(self, node: HierarchyNode, parent_id: str | None = None) -> None:
        if not node.node_id.strip() or not node.label.strip():
            raise ValueError("Node ID and label are required.")
        if node.node_type not in ALLOWED_NODE_TYPES:
            raise ValueError(f"Unsupported node type: {node.node_type}")
        if node.node_id in self.nodes:
            raise ValueError(f"Duplicate node ID: {node.node_id}")
        if parent_id is not None and parent_id not in self.nodes:
            raise ValueError(f"Parent does not exist: {parent_id}")
        self.nodes[node.node_id] = node
        self.children.setdefault(node.node_id, [])
        if parent_id is not None:
            self.parent[node.node_id] = parent_id
            self.children.setdefault(parent_id, []).append(node.node_id)

    def roots(self) -> list[str]:
        return [key for key in self.nodes if key not in self.parent]

    def descendants(self, node_id: str) -> list[str]:
        if node_id not in self.nodes:
            raise KeyError(node_id)
        result, stack = [], list(reversed(self.children.get(node_id, [])))
        while stack:
            current = stack.pop()
            result.append(current)
            stack.extend(reversed(self.children.get(current, [])))
        return result

    def validate(self) -> list[str]:
        errors = []
        roots = self.roots()
        if len(roots) != 1 and self.nodes:
            errors.append(f"Expected one root, found {len(roots)}.")
        for child, parent_id in self.parent.items():
            if parent_id not in self.nodes or child not in self.children.get(parent_id, []):
                errors.append(f"Inconsistent parent-child link: {parent_id} -> {child}.")
        visited, active = set(), set()
        def visit(current):
            if current in active:
                errors.append(f"Cycle detected at {current}.")
                return
            if current in visited:
                return
            active.add(current)
            for child in self.children.get(current, []):
                visit(child)
            active.remove(current)
            visited.add(current)
        for root in roots:
            visit(root)
        if len(visited) != len(self.nodes):
            errors.append("Some nodes are unreachable from the root.")
        return errors
