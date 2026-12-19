"""Modular page renderers for all InfraMind AI Streamlit views."""

from __future__ import annotations

from typing import Any, Dict, List

import pandas as pd
import streamlit as st

from frontend.components.api_client import api_download_bytes, api_get, api_post
from frontend.components.charts import (
    cpu_ram_timeseries_chart,
    disk_bar_chart,
    incident_type_bar_chart,
    severity_donut_chart,
)


def _status_badge(status: str) -> str:
    s = (status or "").lower()
    if s in ("healthy", "resolved", "synced"):
        return f"<span class='badge-healthy'>{status}</span>"
    if s in ("warning", "awaiting feedback", "pending"):
        return f"<span class='badge-warning'>{status}</span>"
    return f"<span class='badge-critical'>{status}</span>"


def _provenance_badge(is_synthetic: bool, mode: str) -> str:
    if is_synthetic or mode == "simulation":
        return "<span class='badge-sim'>SIMULATED DATA</span>"
    return "<span class='badge-live'>LIVE LOCAL (PSUTIL)</span>"


def _kpi_card(label: str, value: Any) -> None:
    st.markdown(
        f"<div class='kpi-card'><div class='kpi-label'>{label}</div>"
        f"<div class='kpi-value'>{value}</div></div>",
        unsafe_allow_html=True,
    )


def render_overview_page() -> None:
    st.markdown("### Infrastructure Overview & Health Telemetry")
    try:
        analytics = api_get("/analytics")
        servers = api_get("/servers")
        metrics_resp = api_get("/metrics", params={"limit": 120})
        incidents = api_get("/incidents", params={"limit": 20})
    except Exception as exc:
        st.error(f"Backend unreachable: {exc}")
        return

    fleet = analytics["fleet"]
    inc_stats = analytics["incidents"]
    learn = analytics["learning"]

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        _kpi_card("Total Servers", fleet["total_servers"])
    with c2:
        _kpi_card("Healthy Servers", fleet["healthy_servers"])
    with c3:
        _kpi_card("Warning Servers", fleet["warning_servers"])
    with c4:
        _kpi_card("Critical Servers", fleet["critical_servers"])

    c5, c6, c7, c8 = st.columns(4)
    with c5:
        _kpi_card("Active Incidents", inc_stats["active"])
    with c6:
        _kpi_card("Resolved Incidents", inc_stats["resolved"])
    with c7:
        mttr = learn["average_resolution_time_seconds"]
        _kpi_card("Mean Time to Resolution", f"{mttr}s" if mttr is not None else "N/A")
    with c8:
        _kpi_card("Stored Experiences", learn["stored_confirmed_experiences"])

    metrics = metrics_resp.get("metrics", [])
    ch1, ch2 = st.columns(2)
    with ch1:
        st.plotly_chart(
            cpu_ram_timeseries_chart(metrics, "cpu_percent", "CPU Utilization Over Time (%)"),
            use_container_width=True,
        )
    with ch2:
        st.plotly_chart(
            cpu_ram_timeseries_chart(metrics, "ram_percent", "RAM Utilization Over Time (%)"),
            use_container_width=True,
        )

    ch3, ch4, ch5 = st.columns(3)
    with ch3:
        st.plotly_chart(disk_bar_chart(servers), use_container_width=True)
    with ch4:
        st.plotly_chart(severity_donut_chart(inc_stats["severity_distribution"]), use_container_width=True)
    with ch5:
        st.plotly_chart(incident_type_bar_chart(inc_stats["type_distribution"]), use_container_width=True)

    st.markdown("#### Server Health Inventory")
    if servers:
        srv_rows = []
        for s in servers:
            lm = s.get("latest_metrics") or {}
            srv_rows.append(
                {
                    "Server": s["name"],
                    "OS": s["os_type"],
                    "Status": s["status"],
                    "Data Source": "Simulated" if s["is_synthetic"] else "Live Local (psutil)",
                    "CPU %": lm.get("cpu_percent", "-"),
                    "RAM %": lm.get("ram_percent", "-"),
                    "Disk %": lm.get("disk_percent", "-"),
                    "Last Seen": s["last_seen"],
                }
            )
        st.dataframe(pd.DataFrame(srv_rows), use_container_width=True, hide_index=True)
    else:
        st.info("No servers monitored yet. Go to Live Monitoring or run the sample data generator.")

    st.markdown("#### Recent Incidents")
    if incidents:
        inc_rows = [
            {
                "ID": i["incident_code"],
                "Server": i["server_name"],
                "Type": i["incident_type"],
                "Severity": i["severity"],
                "Status": i["status"],
                "Source": "Synthetic" if i["is_synthetic"] else "Live",
                "Hindsight": i["hindsight_sync_status"],
                "Detected": i["detected_at"],
            }
            for i in incidents[:10]
        ]
        st.dataframe(pd.DataFrame(inc_rows), use_container_width=True, hide_index=True)
    else:
        st.info("No incidents recorded yet.")


def render_live_monitoring_page() -> None:
    st.markdown("### Live & Simulated Infrastructure Monitoring")
    try:
        settings_info = api_get("/settings/status")
    except Exception as exc:
        st.error(f"Cannot fetch backend settings: {exc}")
        return

    current_mode = settings_info.get("monitoring_mode", "simulation")
    col_a, col_b, col_c = st.columns([2, 2, 2])
    with col_a:
        chosen_mode = st.selectbox(
            "Monitoring Mode",
            options=["simulation", "live"],
            index=0 if current_mode == "simulation" else 1,
            help="Simulation mode runs synthetic servers; Live mode reads your actual laptop via psutil (read-only).",
        )
        if chosen_mode != current_mode:
            api_post("/settings/mode", {"monitoring_mode": chosen_mode})
            st.success(f"Switched monitoring mode to `{chosen_mode}`.")
            st.rerun()
    with col_b:
        if st.button("Collect Metric Sample Now", type="primary", use_container_width=True):
            res = api_get("/metrics", params={"collect_now": True, "mode": chosen_mode, "limit": 25})
            st.success(f"Collected sample in `{chosen_mode}` mode ({len(res.get('collection_events', []))} server check(s)).")
    with col_c:
        scenario = st.selectbox(
            "Simulate Incident Scenario",
            [
                "high_cpu_python_loop",
                "high_cpu_backup_compression",
                "memory_leak",
                "disk_full",
                "db_connection_error",
                "api_timeout",
                "http_500_spike",
                "service_unavailable",
                "healthy",
            ],
        )
        if st.button("Inject Simulated Scenario", use_container_width=True):
            sim_res = api_post("/simulation/generate", {"scenario": scenario, "auto_detect": True})
            det = sim_res.get("detection", {})
            st.warning(
                f"Simulated `{scenario}` on {det.get('server_name')} -> Status: {det.get('status')} | "
                f"Created: {det.get('created_incidents')} | Deduped: {det.get('deduplicated_incidents')}"
            )

    servers = api_get("/servers")
    st.markdown("#### Monitored Nodes")
    for srv in servers:
        lm = srv.get("latest_metrics") or {}
        with st.container():
            st.markdown(
                f"<div class='panel-box'><b>{srv['name']}</b> ({srv['os_type']} | {srv['ip_address']}) "
                f"{_status_badge(srv['status'])} {_provenance_badge(srv['is_synthetic'], srv['mode'])}<br/>"
                f"<small>CPU: <b>{lm.get('cpu_percent', '-')}%</b> | RAM: <b>{lm.get('ram_percent', '-')}%</b> | "
                f"Disk: <b>{lm.get('disk_percent', '-')}%</b> | Processes: {lm.get('active_processes', '-')} | "
                f"Errors: {lm.get('error_count', 0)}</small></div>",
                unsafe_allow_html=True,
            )
            if lm.get("top_processes"):
                with st.expander(f"Top Processes & Logs — {srv['name']}"):
                    st.dataframe(pd.DataFrame(lm["top_processes"]), use_container_width=True, hide_index=True)
                    st.code(lm.get("raw_logs", ""), language="text")


def render_incident_management_page() -> None:
    st.markdown("### Incident Management Queue")
    f1, f2, f3 = st.columns(3)
    with f1:
        status_filter = st.selectbox("Status", ["All", "Open", "Awaiting Feedback", "Resolved", "Escalated"])
    with f2:
        sev_filter = st.selectbox("Severity", ["All", "Critical", "Warning", "Info"])
    with f3:
        mode_filter = st.selectbox("Source Mode", ["All", "simulation", "live"])

    params: Dict[str, Any] = {"limit": 100}
    if status_filter != "All":
        params["status"] = status_filter
    if sev_filter != "All":
        params["severity"] = sev_filter
    if mode_filter != "All":
        params["mode"] = mode_filter

    with st.expander("Create Manual Incident"):
        with st.form("manual_incident_form"):
            srv = st.text_input("Server Name", value="Linux-01")
            title = st.text_input("Incident Title", value="Manual High CPU Investigation")
            itype = st.selectbox(
                "Incident Type",
                [
                    "High CPU Usage",
                    "Memory Exhaustion",
                    "Memory Leak",
                    "Disk Space Shortage",
                    "Database Connection Failure",
                    "API Timeout",
                    "HTTP 500 Errors",
                    "Application Crash",
                    "Service Unavailable",
                ],
            )
            sev = st.selectbox("Severity", ["Warning", "Critical", "Info"])
            cpu = st.number_input("CPU %", min_value=0.0, max_value=100.0, value=92.0)
            ram = st.number_input("RAM %", min_value=0.0, max_value=100.0, value=70.0)
            logs = st.text_area("Raw Logs", value="ERROR worker[401]: CPU spin detected.")
            submitted = st.form_submit_button("Create Incident")
            if submitted:
                created = api_post(
                    "/incidents",
                    {
                        "server_name": srv,
                        "title": title,
                        "incident_type": itype,
                        "severity": sev,
                        "raw_logs": logs,
                        "metrics": {"cpu_percent": cpu, "ram_percent": ram, "disk_percent": 55.0},
                        "mode": "simulation",
                        "is_synthetic": True,
                        "skip_dedup": True,
                    },
                )
                st.success(f"Created incident {created['incident_code']}")

    incidents = api_get("/incidents", params=params)
    if not incidents:
        st.info("No matching incidents found.")
        return

    df = pd.DataFrame(
        [
            {
                "Code": i["incident_code"],
                "Server": i["server_name"],
                "Title": i["title"],
                "Type": i["incident_type"],
                "Severity": i["severity"],
                "Status": i["status"],
                "Occurrences": i["occurrence_count"],
                "Memory Used": "Yes" if i["memory_used"] else "No",
                "Hindsight Sync": i["hindsight_sync_status"],
                "Source": "Synthetic" if i["is_synthetic"] else "Live",
                "Detected At": i["detected_at"],
            }
            for i in incidents
        ]
    )
    st.dataframe(df, use_container_width=True, hide_index=True)


def render_ai_analyzer_page() -> None:
    st.markdown("### AI Incident Analyzer & Engineer Feedback Loop")
    incidents = api_get("/incidents", params={"limit": 100})
    if not incidents:
        st.info("No incidents available. Inject a simulated scenario or collect live metrics first.")
        return

    options = {f"{i['incident_code']} | {i['server_name']} | {i['severity']} | {i['title']}": i["incident_code"] for i in incidents}
    selected_label = st.selectbox("Select Incident to Analyze", list(options.keys()))
    inc_code = options[selected_label]
    inc = api_get(f"/incidents/{inc_code}")

    top1, top2, top3 = st.columns([2, 1, 1])
    with top1:
        st.markdown(
            f"**{inc['incident_code']}** — {inc['title']} "
            f"{_status_badge(inc['severity'])} {_status_badge(inc['status'])} "
            f"{_provenance_badge(inc['is_synthetic'], inc['mode'])}",
            unsafe_allow_html=True,
        )
    with top2:
        if st.button("Analyze WITH Hindsight Memory", type="primary", use_container_width=True):
            with st.spinner("Running LangGraph + Hindsight Recall + LLM..."):
                res = api_post(f"/incidents/{inc_code}/analyze", {"use_memory": True})
                st.session_state[f"last_analysis_{inc_code}"] = res
                st.rerun()
    with top3:
        if st.button("Analyze WITHOUT Memory", use_container_width=True):
            with st.spinner("Running LangGraph without memory..."):
                res = api_post(f"/incidents/{inc_code}/analyze", {"use_memory": False})
                st.session_state[f"last_analysis_{inc_code}"] = res
                st.rerun()

    col_left, col_right = st.columns(2)
    with col_left:
        st.markdown("#### Telemetry & Raw Logs")
        st.json(inc.get("metrics") or {})
        st.code(inc.get("raw_logs") or "No logs attached.", language="text")

    with col_right:
        st.markdown("#### AI Root Cause Analysis (Hypothesis — Requires Human Approval)")
        analysis = inc.get("ai_analysis") or {}
        if analysis:
            st.info(f"**Probable Root Cause:** {analysis.get('probable_root_cause', 'N/A')}")
            st.markdown("**Supporting Evidence:**")
            for ev in analysis.get("supporting_evidence", []):
                st.markdown(f"- {ev}")
            st.markdown("**Recommended Troubleshooting Steps:**")
            for idx, act in enumerate(analysis.get("recommended_actions", []), 1):
                st.markdown(f"{idx}. {act}")
            failed_prev = analysis.get("previous_failed_actions", [])
            if failed_prev:
                st.error("**Previously Failed Actions (Avoid Without New Evidence):**\n" + "\n".join(f"- {f}" for f in failed_prev))
            if analysis.get("uncertainties"):
                st.warning("**Uncertainties / Notices:**\n" + "\n".join(f"- {u}" for u in analysis["uncertainties"]))
        else:
            st.info("Click one of the Analyze buttons above to run the LangGraph incident agent.")

    st.markdown("#### Retrieved Hindsight Historical Memories")
    memories = inc.get("retrieved_memories") or []
    if memories:
        for mem in memories:
            with st.expander(f"Memory: {mem.get('incident_id', 'Past')} | Server: {mem.get('server_name', '')} | Type: {mem.get('memory_type', '')}"):
                st.write(f"**Confirmed Root Cause:** {mem.get('root_cause') or 'See snippet'}")
                st.write(f"**Successful Solution:** {mem.get('successful_solution') or 'N/A'}")
                st.write(f"**Failed Solution:** {mem.get('failed_solution') or 'None'}")
                st.code(mem.get("text", ""), language="text")
    else:
        st.caption("No historical Hindsight memories retrieved for this analysis run.")

    last_res = st.session_state.get(f"last_analysis_{inc_code}")
    if last_res:
        with st.expander("LangGraph Execution Trace & Provider Diagnostics"):
            st.write(f"Provider: `{last_res.get('provider_used')}` | Memory Route: `{last_res.get('memory_route')}`")
            if last_res.get("api_error"):
                st.warning(f"API Notice: {last_res.get('api_error')}")
            st.json(last_res.get("trace", []))

    st.markdown("#### Engineer Feedback & Hindsight Experience Retention")
    with st.form(f"feedback_form_{inc_code}"):
        f_col1, f_col2 = st.columns(2)
        with f_col1:
            fb_action = st.selectbox(
                "Feedback Action",
                ["resolved", "solution_worked", "solution_failed", "unresolved", "escalated"],
                format_func=lambda x: {
                    "resolved": "Mark as Resolved (Solution Worked)",
                    "solution_worked": "Solution Worked (Keep Open)",
                    "solution_failed": "Solution Failed (Record Failure in Hindsight)",
                    "unresolved": "Mark as Unresolved",
                    "escalated": "Escalate Incident",
                }[x],
            )
            actual_rc = st.text_input("Confirmed Actual Root Cause", value=inc.get("actual_root_cause", ""))
            attempted = st.text_input("Attempted Solution", value="")
        with f_col2:
            res_steps = st.text_area("Confirmed Resolution Steps", value=inc.get("resolution_steps", ""))
            comments = st.text_area("Engineer Comments", value="")
            retain_flag = st.checkbox("Retain Confirmed Experience in Hindsight Cloud", value=True)
        if st.form_submit_button("Submit Engineer Feedback & Update Memory", type="primary"):
            fb_res = api_post(
                f"/incidents/{inc_code}/feedback",
                {
                    "action": fb_action,
                    "actual_root_cause": actual_rc,
                    "resolution_steps": res_steps,
                    "attempted_solution": attempted,
                    "comments": comments,
                    "retain_in_hindsight": retain_flag,
                },
            )
            sync_info = fb_res.get("hindsight_retain", {})
            st.success(
                f"Feedback recorded! Status={fb_res['incident']['status']} | "
                f"Hindsight Sync={sync_info.get('sync_status')}"
            )
            if sync_info.get("error"):
                st.warning(f"Hindsight sync note: {sync_info['error']}")


def render_learning_demo_page() -> None:
    st.markdown("### AI Learning Demonstration (60-Second Judge Showcase)")
    st.caption(
        "Controlled before-and-after proof of persistent Hindsight memory across fresh sessions: "
        "Baseline (No Memory) -> Engineer Feedback -> Memory Recall -> Failed Solution Avoidance -> Evidence Discrimination."
    )

    mem_status = api_get("/memory/status")
    if mem_status.get("connected"):
        st.success(f"Hindsight Cloud Connected | Bank: `{mem_status.get('bank_id')}` | Base URL: `{mem_status.get('base_url')}`")
    else:
        st.warning(
            f"Hindsight Cloud Not Connected ({mem_status.get('error')}). "
            "Add `HINDSIGHT_API_KEY` in `.env` for live cloud memory demonstration — results are never faked."
        )

    demo = st.session_state.setdefault("demo_state", {})

    b1, b2, b3, b4, b5, b6 = st.columns(6)
    with b1:
        if st.button("1. Generate Incident", type="primary", use_container_width=True):
            sim = api_post(
                "/incidents",
                {
                    "server_name": "Linux-01",
                    "title": "Demo Scenario 1: High CPU 96% on Linux-01",
                    "incident_type": "High CPU Usage",
                    "severity": "Critical",
                    "raw_logs": (
                        "[DEMO] WARN cpu_monitor: CPU=96%, RAM=72%, Disk=55% on Linux-01.\n"
                        "[DEMO] ERROR batch_worker[4821]: Python batch-processor-service thread spinning at 91.4% CPU."
                    ),
                    "metrics": {
                        "cpu_percent": 96.0,
                        "ram_percent": 72.0,
                        "disk_percent": 55.0,
                        "top_processes": [{"pid": 4821, "name": "python3 batch_worker.py", "cpu_percent": 91.4, "memory_percent": 18.2}],
                    },
                    "skip_dedup": True,
                },
            )
            demo["inc1"] = sim["incident_code"]
            st.success(f"Created {demo['inc1']}")

    with b2:
        if st.button("2. Analyze Without Memory", use_container_width=True):
            if not demo.get("inc1"):
                st.error("Click '1. Generate Incident' first.")
            else:
                demo["without_mem"] = api_post(f"/incidents/{demo['inc1']}/analyze", {"use_memory": False})

    with b3:
        if st.button("3. Save Engineer Feedback", use_container_width=True):
            if not demo.get("inc1"):
                st.error("Click '1. Generate Incident' first.")
            else:
                demo["fb_save"] = api_post(
                    f"/incidents/{demo['inc1']}/feedback",
                    {
                        "action": "resolved",
                        "actual_root_cause": "Python batch processing service (batch_worker.py) contained an infinite retry loop.",
                        "resolution_steps": "Fixed termination condition in batch_worker.py and restarted batch-processor-service.",
                        "attempted_solution": "Fixed batch_worker.py loop logic and restarted service",
                        "comments": "Confirmed Scenario 2 root cause.",
                        "retain_in_hindsight": True,
                    },
                )

    with b4:
        if st.button("4. Analyze With Memory", use_container_width=True):
            inc3 = api_post(
                "/incidents",
                {
                    "server_name": "Linux-01",
                    "title": "Demo Scenario 3: Recurring High CPU 96% on Linux-01",
                    "incident_type": "High CPU Usage",
                    "severity": "Critical",
                    "raw_logs": (
                        "[DEMO] WARN cpu_monitor: CPU=96%, RAM=72%, Disk=55% on Linux-01.\n"
                        "[DEMO] WARN supervisor: High CPU load observed; batch_worker[5102] active at 89.0% CPU."
                    ),
                    "metrics": {
                        "cpu_percent": 96.0,
                        "ram_percent": 72.0,
                        "disk_percent": 55.0,
                        "top_processes": [{"pid": 5102, "name": "python3 batch_worker.py", "cpu_percent": 89.0, "memory_percent": 17.5}],
                    },
                    "skip_dedup": True,
                },
            )
            demo["inc3"] = inc3["incident_code"]
            demo["with_mem"] = api_post(f"/incidents/{demo['inc3']}/analyze", {"use_memory": True})

    with b5:
        if st.button("5. Show Retrieved Memories", use_container_width=True):
            demo["recalled"] = api_post(
                "/memory/recall",
                {"query": "High CPU Usage on Linux-01 Python batch processing service", "server_name": "Linux-01"},
            )

    with b6:
        if st.button("6. Compare Results", use_container_width=True):
            demo["show_compare"] = True

    st.markdown("---")
    s4_col, s5_col = st.columns(2)
    with s4_col:
        if st.button("Scenario 4: Record Failed Solution & Re-Analyze", use_container_width=True):
            if demo.get("inc3"):
                demo["failed_fb"] = api_post(
                    f"/incidents/{demo['inc3']}/feedback",
                    {
                        "action": "solution_failed",
                        "actual_root_cause": "Python batch processing service retry loop still active under malformed payload.",
                        "attempted_solution": "Increased worker thread pool size from 4 to 16",
                        "comments": "Increasing thread pool worsened CPU contention and failed to stop the spin.",
                        "retain_in_hindsight": True,
                    },
                )
                demo["after_failure_analysis"] = api_post(f"/incidents/{demo['inc3']}/analyze", {"use_memory": True})
            else:
                st.warning("Run step 4 first so Scenario 3 incident exists.")

    with s5_col:
        if st.button("Scenario 5: Different Root Cause (pigz Backup)", use_container_width=True):
            inc5 = api_post(
                "/incidents",
                {
                    "server_name": "Linux-01",
                    "title": "Demo Scenario 5: High CPU 94.5% caused by pigz Backup Compression",
                    "incident_type": "High CPU Usage",
                    "severity": "Critical",
                    "raw_logs": (
                        "[DEMO] WARN cpu_monitor: CPU=94.5% on Linux-01.\n"
                        "[DEMO] INFO cron[7705]: Running pigz -9 /var/backups/nightly.tar across 12 cores.\n"
                        "[DEMO] INFO batch-processor-service: idle (0.2% CPU)."
                    ),
                    "metrics": {
                        "cpu_percent": 94.5,
                        "ram_percent": 68.0,
                        "disk_percent": 61.0,
                        "top_processes": [{"pid": 7710, "name": "pigz -9 /var/backups/nightly.tar", "cpu_percent": 88.6, "memory_percent": 9.4}],
                    },
                    "skip_dedup": True,
                },
            )
            demo["inc5"] = inc5["incident_code"]
            demo["diff_cause"] = api_post(f"/incidents/{demo['inc5']}/analyze", {"use_memory": True})

    if demo.get("show_compare") or demo.get("without_mem") or demo.get("with_mem"):
        st.markdown("#### Side-by-Side Comparison: Without Memory vs With Memory")
        left, right = st.columns(2)
        with left:
            st.markdown("**Scenario 1: WITHOUT Memory (Generic Baseline)**")
            if demo.get("without_mem"):
                a1 = demo["without_mem"]["analysis"]
                st.info(a1.get("probable_root_cause", ""))
                st.write("Recommended Actions:", a1.get("recommended_actions", []))
                st.write("Historical Incidents Cited:", a1.get("historical_incidents", []))
            else:
                st.caption("Not run yet.")
        with right:
            st.markdown("**Scenario 3: WITH Hindsight Memory (Experience-Grounded)**")
            if demo.get("with_mem"):
                a3 = demo["with_mem"]["analysis"]
                st.success(a3.get("probable_root_cause", ""))
                st.write("Recommended Actions:", a3.get("recommended_actions", []))
                st.write("Historical Incidents Cited:", a3.get("historical_incidents", []))
            else:
                st.caption("Not run yet.")

    if demo.get("fb_save"):
        st.markdown("**Scenario 2 Retention Status:**")
        st.json(demo["fb_save"].get("hindsight_retain"))
    if demo.get("recalled"):
        st.markdown("**Recalled Hindsight Memories:**")
        st.json(demo["recalled"])
    if demo.get("after_failure_analysis"):
        st.markdown("**Scenario 4 (After Recording Failed Attempt):**")
        st.json(demo["after_failure_analysis"]["analysis"])
    if demo.get("diff_cause"):
        st.markdown("**Scenario 5 (Different Root Cause — Evidence Discrimination):**")
        st.json(demo["diff_cause"]["analysis"])


def render_memory_explorer_page() -> None:
    st.markdown("### Hindsight Memory Explorer")
    status = api_get("/memory/status")
    if status.get("connected"):
        st.success(f"Connected to Hindsight Cloud (`{status.get('base_url')}` | Bank: `{status.get('bank_id')}`)")
    else:
        st.warning(f"Hindsight Cloud status: {status.get('error')}")

    t1, t2, t3 = st.tabs(["Recall Search", "Browse Stored Memories", "Reflect Across Incidents"])

    with t1:
        q = st.text_input("Search Hindsight Memories", value="High CPU Usage Python batch service")
        srv_opt = st.text_input("Optional Server Filter", value="")
        if st.button("Recall from Hindsight", type="primary"):
            res = api_post("/memory/recall", {"query": q, "server_name": srv_opt or None})
            if not res.get("ok"):
                st.error(res.get("error"))
            elif not res.get("memories"):
                st.info("No matching memories returned from Hindsight.")
            else:
                for mem in res["memories"]:
                    st.markdown(
                        f"<div class='panel-box'><b>{mem.get('incident_id')}</b> | Server: {mem.get('server_name')} | "
                        f"Type: {mem.get('memory_type')} | Timestamp: {mem.get('timestamp')}<br/>"
                        f"<b>Root Cause:</b> {mem.get('root_cause') or 'N/A'}<br/>"
                        f"<b>Successful Solution:</b> {mem.get('successful_solution') or 'N/A'}<br/>"
                        f"<b>Failed Solution:</b> {mem.get('failed_solution') or 'None'}</div>",
                        unsafe_allow_html=True,
                    )
                    with st.expander("Source Evidence Text"):
                        st.code(mem.get("text", ""), language="text")

    with t2:
        if st.button("Refresh Hindsight Memory Bank"):
            listed = api_get("/memory/list", params={"limit": 50})
            if not listed.get("ok"):
                st.error(listed.get("error"))
            else:
                st.json(listed.get("items", []))
        st.markdown("#### Local SQLite Confirmed Incident Cache (Relational Store)")
        local_incs = api_get("/incidents", params={"limit": 50})
        confirmed = [i for i in local_incs if i["actual_root_cause"] or i["successful_solution"]]
        if confirmed:
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "Incident ID": i["incident_code"],
                            "Server": i["server_name"],
                            "Root Cause": i["actual_root_cause"],
                            "Successful Solution": i["successful_solution"],
                            "Failed Solutions": ", ".join(i["failed_solutions"]),
                            "Hindsight Sync": i["hindsight_sync_status"],
                            "Memory Ref": i["hindsight_memory_ref"],
                        }
                        for i in confirmed
                    ]
                ),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No confirmed incident experiences in local DB yet.")

    with t3:
        reflect_q = st.text_area(
            "Reflection Prompt",
            value=(
                "Identify recurring infrastructure problems, common root causes, effective strategies, "
                "repeated failed solutions, and preventive maintenance opportunities."
            ),
        )
        if st.button("Run Hindsight Reflect", type="primary"):
            ref_res = api_post("/memory/reflect", {"query": reflect_q})
            if not ref_res.get("ok"):
                st.error(ref_res.get("error"))
            else:
                st.markdown("#### Synthesized Hindsight Reflection")
                st.write(ref_res.get("reflection_text", ""))
                if ref_res.get("based_on"):
                    with st.expander("Supporting Facts Used by Hindsight"):
                        st.json(ref_res["based_on"])


def render_learning_analytics_page() -> None:
    st.markdown("### Learning Analytics (Calculated from Recorded Data)")
    analytics = api_get("/analytics")
    inc = analytics["incidents"]
    learn = analytics["learning"]
    cmp_data = learn["before_vs_after_memory"]

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        _kpi_card("Total Resolved", inc["resolved"])
    with m2:
        _kpi_card("Recurring Incidents", inc["recurring"])
    with m3:
        acc = learn["recommendation_acceptance_rate_pct"]
        _kpi_card("Recommendation Acceptance", f"{acc}%" if acc is not None else "N/A")
    with m4:
        succ = learn["successful_solution_rate_pct"]
        _kpi_card("Successful Solution Rate", f"{succ}%" if succ is not None else "N/A")

    m5, m6, m7, m8 = st.columns(4)
    with m5:
        fail = learn["failed_solution_rate_pct"]
        _kpi_card("Failed Solution Rate", f"{fail}%" if fail is not None else "N/A")
    with m6:
        mttr = learn["average_resolution_time_seconds"]
        _kpi_card("Avg Resolution Time", f"{mttr}s" if mttr is not None else "N/A")
    with m7:
        _kpi_card("Memory Retrieval Usage", f"{learn['memory_retrieval_usage_pct']}%")
    with m8:
        _kpi_card("Hindsight Synced", learn["hindsight_synced_count"])

    st.markdown("#### Before-Memory vs After-Memory Observed Comparison")
    comp_df = pd.DataFrame(
        [
            {
                "Cohort": "Without Hindsight Memory",
                "Incidents": cmp_data["without_memory_count"],
                "Avg MTTR (s)": cmp_data["without_memory_avg_mttr_seconds"] if cmp_data["without_memory_avg_mttr_seconds"] is not None else "N/A",
                "Recommendation Acceptance (%)": cmp_data["without_memory_acceptance_pct"] if cmp_data["without_memory_acceptance_pct"] is not None else "N/A",
            },
            {
                "Cohort": "With Hindsight Memory",
                "Incidents": cmp_data["with_memory_count"],
                "Avg MTTR (s)": cmp_data["with_memory_avg_mttr_seconds"] if cmp_data["with_memory_avg_mttr_seconds"] is not None else "N/A",
                "Recommendation Acceptance (%)": cmp_data["with_memory_acceptance_pct"] if cmp_data["with_memory_acceptance_pct"] is not None else "N/A",
            },
        ]
    )
    st.dataframe(comp_df, use_container_width=True, hide_index=True)


def render_runbook_library_page() -> None:
    st.markdown("### Troubleshooting Runbook Library")
    runbooks = api_get("/runbooks")
    if not runbooks:
        st.info("No runbooks found.")
        return
    titles = [f"{rb['title']} ({rb['filename']})" for rb in runbooks]
    choice = st.selectbox("Select Runbook", titles)
    selected = runbooks[titles.index(choice)]
    st.markdown(selected["content"])


def render_reports_page() -> None:
    st.markdown("### Incident & Infrastructure Health Reports")
    incidents = api_get("/incidents", params={"limit": 100})

    c1, c2 = st.columns(2)
    with c1:
        if incidents:
            inc_codes = [i["incident_code"] for i in incidents]
            target_inc = st.selectbox("Select Incident for Report", inc_codes)
            if st.button("Generate Incident Report (HTML + PDF)", type="primary"):
                rep = api_post("/reports/generate", {"report_type": "incident", "incident_code": target_inc})
                st.success(f"Generated {rep['report_code']}")
        else:
            st.info("No incidents to report on yet.")

    with c2:
        st.write("Generate a fleet-wide daily infrastructure health summary.")
        if st.button("Generate Daily Health Report (HTML + PDF)"):
            rep = api_post("/reports/generate", {"report_type": "daily_health"})
            st.success(f"Generated {rep['report_code']}")

    reports = api_get("/reports")
    if reports:
        st.markdown("#### Generated Reports")
        for r in reports[:15]:
            rc1, rc2, rc3 = st.columns([4, 1, 1])
            with rc1:
                st.write(f"**{r['report_code']}** — {r['title']} ({r['created_at']})")
            with rc2:
                html_bytes = api_download_bytes(f"/reports/{r['report_code']}/download", {"fmt": "html"})
                st.download_button(
                    "HTML",
                    data=html_bytes,
                    file_name=f"{r['report_code']}.html",
                    mime="text/html",
                    key=f"dl_html_{r['report_code']}",
                )
            with rc3:
                pdf_bytes = api_download_bytes(f"/reports/{r['report_code']}/download", {"fmt": "pdf"})
                st.download_button(
                    "PDF",
                    data=pdf_bytes,
                    file_name=f"{r['report_code']}.pdf",
                    mime="application/pdf",
                    key=f"dl_pdf_{r['report_code']}",
                )


def render_settings_page() -> None:
    st.markdown("### System Configuration & Connectivity Diagnostics")
    check_ext = st.checkbox("Verify live external connectivity (Groq & Hindsight Cloud)", value=False)
    status = api_get("/settings/status", params={"check_external": check_ext})
    st.json(status)

    st.markdown("#### Runtime Provider Controls")
    new_llm = st.selectbox(
        "Primary LLM Provider",
        ["groq", "ollama", "fallback"],
        index=["groq", "ollama", "fallback"].index(status.get("llm_provider", "groq"))
        if status.get("llm_provider") in ("groq", "ollama", "fallback")
        else 0,
    )
    if st.button("Apply LLM Provider Setting"):
        api_post("/settings/mode", {"llm_provider": new_llm})
        st.success(f"LLM Provider updated to `{new_llm}`.")

    st.info(
        "Credentials are never stored or displayed in the browser. Enter `GROQ_API_KEY` and `HINDSIGHT_API_KEY` "
        "privately in your local `.env` file and restart the backend to activate cloud AI and Hindsight Cloud."
    )
