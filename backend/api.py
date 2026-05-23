"""FastAPI server for ch17 temporal-network query studio.

Mirrors runManualQuery(): user picks a day window + focal node + min degree;
we filter the edge spell list and report counts, qualifying nodes, BFS reach,
and mixing totals.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict, deque
from pathlib import Path
from typing import Any, Dict, List, Set

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_DASHBOARD_PATH = _PROJECT_ROOT / "outputs" / "backend" / "dashboard.json"


def _load() -> Dict[str, Any]:
    if not _DASHBOARD_PATH.exists():
        raise RuntimeError(f"{_DASHBOARD_PATH} missing; run run/run_pipeline.ps1 first.")
    return json.loads(_DASHBOARD_PATH.read_text(encoding="utf-8"))


_DASHBOARD = _load()
_MANUAL = _DASHBOARD.get("manual_demo") or {}
_EDGE_SPELLS: List[Dict[str, Any]] = list(_MANUAL.get("edge_spells") or [])
_DEFAULT_START = int(_MANUAL.get("default_start_day", 1))
_DEFAULT_END = int(_MANUAL.get("default_end_day", _DEFAULT_START))
_DEFAULT_FOCAL = int(_MANUAL.get("default_focal_node", 0))
_DEFAULT_MIN_DEG = int(_MANUAL.get("default_min_degree", 0))

_FIELD_SCHEMA = [
    {"name": "startDay", "label": "Start day", "default": _DEFAULT_START},
    {"name": "endDay", "label": "End day", "default": _DEFAULT_END},
    {"name": "focalNode", "label": "Focal node id", "default": _DEFAULT_FOCAL},
    {"name": "minDegree", "label": "Minimum degree", "default": _DEFAULT_MIN_DEG},
]

_SCHEMA = {
    "input_type": "temporal_window",
    "field_schema": _FIELD_SCHEMA,
    "active_nodes": _MANUAL.get("active_nodes") or [],
    "edge_spell_count": len(_EDGE_SPELLS),
}


class PredictRequest(BaseModel):
    values: Dict[str, Any] | None = None


def create_app(title: str, predict_fn, schema_dict: Dict[str, Any]) -> FastAPI:
    app = FastAPI(title=title)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/schema")
    def schema() -> Dict[str, Any]:
        return schema_dict

    @app.post("/predict")
    def predict_endpoint(payload: PredictRequest) -> Dict[str, Any]:
        try:
            return predict_fn(payload.model_dump(exclude_none=True))
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/")
    def root() -> Dict[str, str]:
        return {"status": "ok", "title": title}

    return app


def _bfs(adjacency: Dict[int, Set[int]], start: int) -> Set[int]:
    seen: Set[int] = {start}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        for neighbor in adjacency.get(current, ()):
            if neighbor in seen:
                continue
            seen.add(neighbor)
            queue.append(neighbor)
    return seen


def predict(payload: Dict[str, Any]) -> Dict[str, Any]:
    values = payload.get("values", payload)
    if not isinstance(values, dict):
        raise ValueError("payload.values must be an object")
    try:
        start_day = int(values.get("startDay", _DEFAULT_START))
        end_day = int(values.get("endDay", start_day))
        focal_node = int(values.get("focalNode", _DEFAULT_FOCAL))
        min_degree = int(values.get("minDegree", 0))
    except (TypeError, ValueError) as exc:
        raise ValueError("startDay, endDay, focalNode, minDegree must be integers") from exc

    overlapping = [
        e for e in _EDGE_SPELLS
        if int(e.get("start_day", 0)) <= end_day and int(e.get("end_day", 0)) >= start_day
    ]

    degree: Dict[int, int] = defaultdict(int)
    adjacency: Dict[int, Set[int]] = defaultdict(set)
    mixing: Dict[str, int] = defaultdict(int)

    for edge in overlapping:
        source = int(edge.get("sender", -1))
        target = int(edge.get("receiver", -1))
        degree[source] += 1
        degree[target] += 1
        adjacency[source].add(target)
        label = f"{edge.get('source_level')} → {edge.get('target_level')}"
        mixing[label] += 1

    qualifying = sorted(
        [{"node": n, "degree": d} for n, d in degree.items() if d >= min_degree],
        key=lambda r: r["degree"], reverse=True,
    )
    reachable = _bfs(adjacency, focal_node)
    top_mixing = sorted(
        ({"pattern": k, "count": v} for k, v in mixing.items()),
        key=lambda r: r["count"], reverse=True,
    )[:10]

    return {
        "prediction": {
            "window": {"start_day": start_day, "end_day": end_day},
            "overlapping_edges": len(overlapping),
            "qualifying_nodes": len(qualifying),
            "reachable_from_focal": len(reachable),
            "focal_node": focal_node,
        },
        "top_mixing": top_mixing,
        "qualifying_nodes": qualifying[:30],
        "echo": {"values": values},
    }


app = create_app(
    title="ch17 Temporal Network Observatory",
    predict_fn=predict,
    schema_dict=_SCHEMA,
)
