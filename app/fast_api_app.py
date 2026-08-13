# Copyright 2026 Google LLC
# FastAPI Web App & REST Proxy for OpenStack Infrastructure Agent Dashboard

import os
import json
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, Response, JSONResponse, RedirectResponse
from pydantic import BaseModel

from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types

from app.tools import (
    fetch_redfish_telemetry,
    openstack_node_evacuate,
    servicenow_incident_api,
    get_ecosystem_heatmap,
    get_endpoint_control_plane_health,
    run_synthetic_vm_test,
    get_az_flavor_capacity,
    triage_hardware_fault,
    openstack_node_lifecycle,
    validate_node_health,
    get_cluster_telemetry,
    read_datacenter_incidents_firestore,
    create_datacenter_incident_firestore,
    update_datacenter_incident_firestore,
)
from app.mock_db import get_recent_activity_logs

app = FastAPI(title="OpenStack Infrastructure Agent Dashboard API")

# Serve static files (HTML, CSS, JS)
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/")
async def root_redirect():
    """Redirect root path to /dashboard."""
    return RedirectResponse(url="/dashboard")


@app.get("/dashboard", response_class=HTMLResponse)
async def serve_dashboard():
    dashboard_path = os.path.join(static_dir, "dashboard.html")
    if os.path.exists(dashboard_path):
        with open(dashboard_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse("<h1>Dashboard not found</h1>", status_code=404)


@app.get("/api/heatmap")
async def api_heatmap():
    """Returns 50-endpoint Control Plane & Infrastructure Health Heatmap matrix."""
    return Response(content=get_ecosystem_heatmap(), media_type="application/json")


@app.get("/api/activity-feed")
async def api_activity_feed():
    """Returns background autonomous activity stream logs."""
    return JSONResponse(content={"status": "SUCCESS", "logs": get_recent_activity_logs()})


@app.get("/api/control-plane/{endpoint_id}")
async def api_control_plane_health(endpoint_id: str):
    """Returns control plane health for an endpoint (e.g. MCC-1, CDC-3)."""
    return Response(content=get_endpoint_control_plane_health(endpoint_id), media_type="application/json")


@app.get("/api/capacity/{endpoint_id}")
async def api_capacity(endpoint_id: str):
    """Returns AZ raw resources and VM flavor deployable capacity for an endpoint."""
    return Response(content=get_az_flavor_capacity(endpoint_id=endpoint_id, az="all", flavor="all"), media_type="application/json")


@app.post("/api/synthetic-test/{endpoint_id}")
async def api_synthetic_test(endpoint_id: str):
    """Triggers synthetic VM deployment test on an endpoint."""
    return Response(content=run_synthetic_vm_test(endpoint_id=endpoint_id, az="az1", flavor="m1.medium"), media_type="application/json")


class ChatRequest(BaseModel):
    message: str


@app.post("/api/chat")
async def api_chat(req: ChatRequest):
    """Handles agent prompt queries from web UI."""
    msg = req.message.lower()
    if "heatmap" in msg or "all endpoints" in msg or "50 endpoints" in msg:
        res = get_ecosystem_heatmap()
    elif "redfish" in msg or "bmc" in msg or "sel" in msg:
        res = fetch_redfish_telemetry("10.240.12.142")
    elif "evacuate" in msg or "live migrate" in msg:
        res = openstack_node_evacuate("mcc1-compute-0142", "MCC-1", "az1")
    elif "servicenow" in msg or "ticket" in msg or "incident" in msg:
        res = servicenow_incident_api("status", ticket_id="INC-8839201")
    elif "capacity" in msg or "flavor" in msg:
        res = get_az_flavor_capacity("MCC-1")
    else:
        res = get_endpoint_control_plane_health("MCC-1")

    return JSONResponse(content={"response": res})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
