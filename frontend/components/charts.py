"""Plotly dark-navy visualizations for InfraMind AI."""

from __future__ import annotations

from typing import Any, Dict, List

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

_PLOT_LAYOUT = dict(
    paper_bgcolor="rgba(15, 28, 51, 0.9)",
    plot_bgcolor="rgba(10, 18, 34, 0.9)",
    font=dict(color="#e2e8f0"),
    margin=dict(l=30, r=20, t=42, b=30),
)


def cpu_ram_timeseries_chart(metrics: List[Dict[str, Any]], metric_field: str, title: str) -> go.Figure:
    if not metrics:
        fig = go.Figure()
        fig.update_layout(title=title, **_PLOT_LAYOUT)
        return fig
    df = pd.DataFrame(metrics)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp")
    fig = px.line(
        df,
        x="timestamp",
        y=metric_field,
        color="server_name",
        markers=True,
        title=title,
        color_discrete_sequence=["#22d3ee", "#3b82f6", "#10b981", "#f59e0b", "#a855f7", "#ef4444"],
    )
    fig.update_yaxes(range=[0, 105], gridcolor="#1e3a5f")
    fig.update_xaxes(gridcolor="#1e3a5f")
    fig.update_layout(**_PLOT_LAYOUT)
    return fig


def disk_bar_chart(servers: List[Dict[str, Any]]) -> go.Figure:
    rows = []
    for srv in servers:
        latest = srv.get("latest_metrics") or {}
        if "disk_percent" in latest:
            rows.append(
                {
                    "server": srv["name"],
                    "disk_percent": latest["disk_percent"],
                    "status": srv["status"],
                }
            )
    if not rows:
        fig = go.Figure()
        fig.update_layout(title="Disk Utilization (%)", **_PLOT_LAYOUT)
        return fig
    df = pd.DataFrame(rows)
    color_map = {"Healthy": "#10b981", "Warning": "#f59e0b", "Critical": "#ef4444"}
    fig = px.bar(
        df,
        x="server",
        y="disk_percent",
        color="status",
        color_discrete_map=color_map,
        title="Latest Disk Utilization (%) by Server",
    )
    fig.update_yaxes(range=[0, 105], gridcolor="#1e3a5f")
    fig.update_layout(**_PLOT_LAYOUT)
    return fig


def severity_donut_chart(severity_dist: Dict[str, int]) -> go.Figure:
    if not severity_dist:
        fig = go.Figure()
        fig.update_layout(title="Incident Severity Distribution", **_PLOT_LAYOUT)
        return fig
    labels = list(severity_dist.keys())
    values = list(severity_dist.values())
    color_map = {"Critical": "#ef4444", "Warning": "#f59e0b", "Info": "#3b82f6"}
    colors = [color_map.get(lbl, "#06b6d4") for lbl in labels]
    fig = go.Figure(
        data=[go.Pie(labels=labels, values=values, hole=0.55, marker=dict(colors=colors))]
    )
    fig.update_layout(title="Incident Severity Distribution", **_PLOT_LAYOUT)
    return fig


def incident_type_bar_chart(type_dist: Dict[str, int]) -> go.Figure:
    if not type_dist:
        fig = go.Figure()
        fig.update_layout(title="Incidents by Type", **_PLOT_LAYOUT)
        return fig
    df = pd.DataFrame({"Incident Type": list(type_dist.keys()), "Count": list(type_dist.values())})
    fig = px.bar(
        df,
        x="Incident Type",
        y="Count",
        title="Incident Distribution by Type",
        color_discrete_sequence=["#06b6d4"],
    )
    fig.update_yaxes(gridcolor="#1e3a5f")
    fig.update_layout(**_PLOT_LAYOUT)
    return fig
