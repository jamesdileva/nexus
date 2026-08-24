"""KnowledgeGraphService: preview graph of apps, workflows, and friction.

Derived view of current behavioral data only; the result is served
directly by the API instead of being persisted (a stored snapshot would
go stale immediately and duplicate source-of-truth rows). A dedicated
graph store remains future work per Master Architecture §19.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlmodel import Session

from app.repositories.activity import ActivityRepository
from app.repositories.behavior import BehaviorRepository


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class KnowledgeGraphService:
    """Builds a simplified app/workflow/friction graph for preview UIs."""

    WINDOW_DAYS = 30
    TOP_APPS_LIMIT = 8
    FRICTION_LINKED = "affects"
    WORKFLOW_INVOLVES = "involves"

    def __init__(self, session: Session, window_days: int = WINDOW_DAYS) -> None:
        self.session = session
        self.window_days = window_days

    def build_graph(self, user_id: str) -> dict[str, Any]:
        """Return {"generated_at", "nodes", "edges"} sorted deterministically."""
        nodes: dict[str, dict[str, Any]] = {}
        edges: list[dict[str, str]] = []
        behavior = BehaviorRepository(self.session)

        breakdown = ActivityRepository(self.session).get_app_breakdown(
            user_id, self.window_days
        )[: self.TOP_APPS_LIMIT]
        for row in breakdown:
            nodes[f"app:{row['application']}"] = {
                "id": f"app:{row['application']}",
                "type": "app",
                "label": row["application"],
                "weight": float(row["total_ms"]),
            }

        workflow_nodes: list[dict[str, Any]] = []
        for pattern in behavior.get_workflows(user_id):
            node = {
                "id": f"workflow:{pattern.id}",
                "type": "workflow",
                "label": pattern.name,
                "weight": float(pattern.frequency),
            }
            workflow_nodes.append(node)
            nodes[node["id"]] = node
            for application in pattern.sequence or []:
                app_node = self._ensure_app_node(nodes, application)
                edges.append(
                    {
                        "source": node["id"],
                        "target": app_node["id"],
                        "relation": self.WORKFLOW_INVOLVES,
                    }
                )

        profile = behavior.get_latest_profile(user_id)
        if profile is not None:
            for index, signal in enumerate(profile.pain_points or []):
                friction_type = str(signal.get("type", "unknown"))
                node = {
                    "id": f"friction:{index}:{friction_type}",
                    "type": "friction",
                    "label": friction_type,
                    "weight": float(signal.get("count", 0)),
                }
                nodes[node["id"]] = node
                context = str(signal.get("context", "")).lower()
                for target in self._linked_apps(context, nodes):
                    edges.append(
                        {
                            "source": node["id"],
                            "target": target,
                            "relation": self.FRICTION_LINKED,
                        }
                    )

        return {
            "generated_at": _utcnow().isoformat(),
            "nodes": sorted(nodes.values(), key=lambda item: item["id"]),
            "edges": sorted(edges, key=lambda edge: (edge["source"], edge["target"])),
        }

    def get_relationships(self, user_id: str, node_id: str) -> dict[str, Any]:
        """Subgraph of one node plus its direct neighbors."""
        graph = self.build_graph(user_id)
        adjacent = [
            edge
            for edge in graph["edges"]
            if node_id in (edge["source"], edge["target"])
        ]
        if node_id not in {node["id"] for node in graph["nodes"]}:
            raise ValueError(f"Unknown node: {node_id}")
        neighbor_ids = {node_id} | {
            edge["target"] if edge["source"] == node_id else edge["source"]
            for edge in adjacent
        }
        return {
            "nodes": [
                node for node in graph["nodes"] if node["id"] in neighbor_ids
            ],
            "edges": adjacent,
        }

    @staticmethod
    def _ensure_app_node(
        nodes: dict[str, dict[str, Any]], application: str
    ) -> dict[str, Any]:
        """Reuse or create an app node so sequence members always appear."""
        node_id = f"app:{application}"
        if node_id not in nodes:
            nodes[node_id] = {
                "id": node_id,
                "type": "app",
                "label": application,
                "weight": 0.0,
            }
        return nodes[node_id]

    def _linked_apps(
        self, context: str, nodes: dict[str, dict[str, Any]]
    ) -> list[str]:
        """App node IDs whose name appears in a friction context string."""
        return [
            node["id"]
            for node in sorted(nodes.values(), key=lambda item: item["id"])
            if node["type"] == "app" and node["label"].lower() in context
        ]
