from __future__ import annotations

import json
from math import ceil, floor
from pathlib import Path

import networkx as nx
import pandas as pd


EXPERT_MAP = {1: "Expert", 2: "Student", 3: "Teacher"}


def project_paths() -> dict[str, Path]:
    root = Path(__file__).resolve().parent.parent
    processed_dir = root / "data" / "processed"
    output_dir = root / "outputs" / "backend"
    processed_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    return {
        "root": root,
        "processed_dir": processed_dir,
        "output_dir": output_dir,
        "edges_path": root / "data" / "raw" / "DLT1 Edgelist.csv",
        "nodes_path": root / "data" / "raw" / "DLT1 Nodes.csv",
    }


def clean_columns(frame: pd.DataFrame) -> pd.DataFrame:
    cleaned = frame.copy()
    cleaned.columns = [str(column).strip().lower().replace(" ", "_") for column in cleaned.columns]
    return cleaned


def load_data(nodes_path: Path, edges_path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    nodes = clean_columns(pd.read_csv(nodes_path))
    edges = clean_columns(pd.read_csv(edges_path))
    nodes["expert_level"] = nodes["experience"].map(EXPERT_MAP).fillna("Unknown")
    return nodes, edges


def prepare_temporal_edges(nodes: pd.DataFrame, edges: pd.DataFrame) -> pd.DataFrame:
    temporal = edges[edges["sender"] != edges["receiver"]].copy()
    temporal["timestamp"] = pd.to_datetime(temporal["timestamp"], format="%m/%d/%y %H:%M")
    min_time = temporal["timestamp"].min()
    temporal["new_date"] = ((temporal["timestamp"] - min_time).dt.total_seconds() / (24 * 60 * 60)).round(2)
    temporal = temporal.groupby("discussion_title", group_keys=False).filter(lambda frame: len(frame) > 1).copy()

    spells = (
        temporal.groupby("discussion_title", as_index=False)
        .agg(start=("new_date", "min"), end=("new_date", "max"), duration=("new_date", lambda series: series.max() - series.min()))
    )
    temporal = temporal.merge(spells, on="discussion_title", how="left")
    temporal["start_day"] = temporal["start"].map(lambda value: floor(float(value)) + 1)
    temporal["end_day"] = temporal["end"].map(lambda value: ceil(float(value)) + 1)

    node_lookup = nodes.set_index("uid")
    temporal["source_level"] = temporal["sender"].map(node_lookup["expert_level"]).fillna("Unknown")
    temporal["target_level"] = temporal["receiver"].map(node_lookup["expert_level"]).fillna("Unknown")
    return temporal


def build_static_graph(nodes: pd.DataFrame, temporal_edges: pd.DataFrame) -> nx.DiGraph:
    aggregated = (
        temporal_edges.groupby(["sender", "receiver"], as_index=False)
        .size()
        .rename(columns={"size": "weight"})
    )
    graph = nx.DiGraph()
    node_records = nodes.set_index("uid").to_dict(orient="index")
    for node_id, attributes in node_records.items():
        graph.add_node(int(node_id), **attributes)
    for _, row in aggregated.iterrows():
        graph.add_edge(int(row["sender"]), int(row["receiver"]), weight=int(row["weight"]))
    return graph


def degree_centralization(graph: nx.DiGraph) -> float:
    node_count = graph.number_of_nodes()
    if node_count <= 2:
        return 0.0
    degrees = [degree for _, degree in graph.degree()]
    max_degree = max(degrees, default=0)
    numerator = sum(max_degree - degree for degree in degrees)
    denominator = (node_count - 1) * (node_count - 2)
    return float(numerator / denominator) if denominator else 0.0


def build_daily_views(temporal_edges: pd.DataFrame, active_nodes: list[int], max_day: int) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    active_set = set(active_nodes)
    filtered = temporal_edges[temporal_edges["sender"].isin(active_set) & temporal_edges["receiver"].isin(active_set)].copy()

    daily_rows: list[dict[str, object]] = []
    node_rows: list[dict[str, object]] = []
    mixing_rows: list[dict[str, object]] = []

    for day in range(1, max_day + 1):
        active_edges = filtered[(filtered["start_day"] <= day) & (filtered["end_day"] >= day)].copy()
        aggregated = (
            active_edges.groupby(["sender", "receiver"], as_index=False)
            .size()
            .rename(columns={"size": "weight"})
        )

        graph = nx.DiGraph()
        graph.add_nodes_from(active_nodes)
        for _, row in aggregated.iterrows():
            graph.add_edge(int(row["sender"]), int(row["receiver"]), weight=int(row["weight"]))

        degree = dict(graph.degree())
        in_degree = dict(graph.in_degree())
        out_degree = dict(graph.out_degree())
        edge_count = int(graph.number_of_edges())
        density = float(nx.density(graph)) if graph.number_of_nodes() > 1 else 0.0
        reciprocity = float(nx.reciprocity(graph) or 0.0) if edge_count else 0.0
        centralization = degree_centralization(graph)
        top_node = max(degree, key=degree.get) if degree else None

        daily_rows.append(
            {
                "day": day,
                "active_edges": edge_count,
                "total_weight": int(aggregated["weight"].sum()) if not aggregated.empty else 0,
                "density": round(density, 4),
                "reciprocity": round(reciprocity, 4),
                "degree_centralization": round(centralization, 4),
                "formation": int((filtered["start_day"] == day).sum()),
                "dissolution": int((filtered["end_day"] == day).sum()),
                "top_node": int(top_node) if top_node is not None else None,
                "top_degree": int(degree.get(top_node, 0)) if top_node is not None else 0,
            }
        )

        for node_id in active_nodes:
            node_rows.append(
                {
                    "day": day,
                    "node_id": int(node_id),
                    "degree": int(degree.get(node_id, 0)),
                    "in_degree": int(in_degree.get(node_id, 0)),
                    "out_degree": int(out_degree.get(node_id, 0)),
                }
            )

        day_mixing = (
            active_edges.groupby(["source_level", "target_level"], as_index=False)
            .size()
            .rename(columns={"size": "frequency"})
        )
        for _, row in day_mixing.iterrows():
            mixing_rows.append(
                {
                    "day": day,
                    "mixing": f"{row['source_level']} → {row['target_level']}",
                    "frequency": int(row["frequency"]),
                }
            )

    return pd.DataFrame(daily_rows), pd.DataFrame(node_rows), pd.DataFrame(mixing_rows)


def build_overall_node_metrics(static_graph: nx.DiGraph, nodes: pd.DataFrame, active_nodes: list[int]) -> pd.DataFrame:
    active_graph = static_graph.subgraph(active_nodes).copy()
    pagerank = nx.pagerank(active_graph, weight="weight")
    betweenness = nx.betweenness_centrality(active_graph, weight="weight", normalized=True)
    node_lookup = nodes.set_index("uid")

    rows: list[dict[str, object]] = []
    for node_id in active_nodes:
        attributes = node_lookup.loc[node_id].to_dict()
        rows.append(
            {
                "node_id": int(node_id),
                "expert_level": attributes.get("expert_level"),
                "role1": attributes.get("role1"),
                "country": attributes.get("country"),
                "Degree": int(active_graph.degree(node_id)),
                "InDegree": int(active_graph.in_degree(node_id)),
                "OutDegree": int(active_graph.out_degree(node_id)),
                "Pagerank": float(pagerank.get(node_id, 0.0)),
                "Betweenness": float(betweenness.get(node_id, 0.0)),
            }
        )
    return pd.DataFrame(rows).sort_values(["Pagerank", "Degree"], ascending=[False, False]).reset_index(drop=True)


def build_weekly_summary(daily_metrics: pd.DataFrame) -> pd.DataFrame:
    weekly = daily_metrics.copy()
    weekly["week_label"] = weekly["day"].map(lambda day: f"Week {((int(day) - 1) // 7) + 1}")
    return (
        weekly.groupby("week_label", as_index=False)
        .agg(
            avg_density=("density", "mean"),
            avg_reciprocity=("reciprocity", "mean"),
            max_active_edges=("active_edges", "max"),
            total_formations=("formation", "sum"),
            total_dissolutions=("dissolution", "sum"),
        )
    )


def build_top_trajectories(node_daily: pd.DataFrame) -> pd.DataFrame:
    top_nodes = (
        node_daily.groupby("node_id", as_index=False)["degree"]
        .max()
        .sort_values("degree", ascending=False)
        .head(5)["node_id"]
        .tolist()
    )
    return node_daily[node_daily["node_id"].isin(top_nodes)].copy()


def build_mixing_series(mixing_daily: pd.DataFrame) -> pd.DataFrame:
    top_labels = (
        mixing_daily.groupby("mixing", as_index=False)["frequency"]
        .sum()
        .sort_values("frequency", ascending=False)
        .head(6)["mixing"]
        .tolist()
    )
    return mixing_daily[mixing_daily["mixing"].isin(top_labels)].copy()


def build_dashboard_payload(
    overview: dict[str, object],
    daily_metrics: pd.DataFrame,
    weekly_summary: pd.DataFrame,
    top_trajectories: pd.DataFrame,
    mixing_series: pd.DataFrame,
    overall_nodes: pd.DataFrame,
    temporal_edges: pd.DataFrame,
    active_nodes: list[int],
) -> dict[str, object]:
    focal_default = 44 if 44 in active_nodes else int(active_nodes[0])
    edge_spells = temporal_edges[temporal_edges["sender"].isin(active_nodes) & temporal_edges["receiver"].isin(active_nodes)][
        ["sender", "receiver", "start_day", "end_day", "source_level", "target_level", "discussion_title"]
    ]

    return {
        "project": {
            "title": "Temporal Network Analysis for Understanding Student Collaboration Over Time",
            "generated_at": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
            "backend": "Python",
            "source_chapter": "Chapter 17",
            "source_qmd": "ch17-tna.qmd",
            "source_notebook": "ch17-temporal-networks.ipynb",
        },
        "overview": overview,
        "daily_metrics": json.loads(daily_metrics.to_json(orient="records")),
        "weekly_summary": json.loads(weekly_summary.round(4).to_json(orient="records")),
        "top_trajectories": json.loads(top_trajectories.to_json(orient="records")),
        "mixing_series": json.loads(mixing_series.to_json(orient="records")),
        "top_nodes": json.loads(overall_nodes.head(120).round(4).to_json(orient="records")),
        "manual_demo": {
            "default_start_day": 1,
            "default_end_day": 28,
            "default_focal_node": focal_default,
            "default_min_degree": 1,
            "active_nodes": json.loads(overall_nodes[["node_id", "expert_level", "role1", "country"]].to_json(orient="records")),
            "edge_spells": json.loads(edge_spells.to_json(orient="records")),
        },
    }


def run_pipeline() -> dict[str, object]:
    paths = project_paths()
    nodes, edges = load_data(paths["nodes_path"], paths["edges_path"])
    temporal_edges = prepare_temporal_edges(nodes, edges)
    static_graph = build_static_graph(nodes, temporal_edges)
    active_nodes = sorted([int(node_id) for node_id, degree in static_graph.degree() if degree > 20])
    max_day = int(temporal_edges["end_day"].max())

    daily_metrics, node_daily, mixing_daily = build_daily_views(temporal_edges, active_nodes, max_day)
    overall_nodes = build_overall_node_metrics(static_graph, nodes, active_nodes)
    weekly_summary = build_weekly_summary(daily_metrics)
    top_trajectories = build_top_trajectories(node_daily)
    mixing_series = build_mixing_series(mixing_daily)

    overview = {
        "total_nodes": int(nodes["uid"].nunique()),
        "filtered_edges": int(len(temporal_edges)),
        "active_nodes": int(len(active_nodes)),
        "max_day": max_day,
        "discussions": int(temporal_edges["discussion_title"].nunique()),
        "peak_active_edges": int(daily_metrics["active_edges"].max()),
        "peak_day": int(daily_metrics.sort_values("active_edges", ascending=False).iloc[0]["day"]),
        "peak_density": float(daily_metrics["density"].max()),
        "avg_reciprocity": round(float(daily_metrics["reciprocity"].mean()), 4),
    }

    node_daily.to_csv(paths["processed_dir"] / "node_daily_metrics.csv", index=False)
    daily_metrics.to_csv(paths["output_dir"] / "daily_metrics.csv", index=False)
    weekly_summary.to_csv(paths["output_dir"] / "weekly_summary.csv", index=False)
    overall_nodes.to_csv(paths["output_dir"] / "top_nodes.csv", index=False)

    payload = build_dashboard_payload(
        overview,
        daily_metrics,
        weekly_summary,
        top_trajectories,
        mixing_series,
        overall_nodes,
        temporal_edges,
        active_nodes,
    )
    (paths["output_dir"] / "dashboard.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    result = run_pipeline()
    print(json.dumps(result["overview"], indent=2))