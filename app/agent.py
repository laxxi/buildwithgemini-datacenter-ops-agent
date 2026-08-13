# Copyright 2026 Google LLC
# OpenStack Infrastructure & Data Center Hardware Agent

from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.code_executors import AgentEngineSandboxCodeExecutor
from google.genai import types
import vertexai

def _get_sandbox_code_executor():
    project_id = "qwiklabs-gcp-03-64d0b4f6bbbd"
    location = "us-central1"
    agent_engine_resource_name = None
    try:
        client = vertexai.Client(project=project_id, location=location)
        engines = list(client.agent_engines.list())
        if engines and hasattr(engines[0], "api_resource") and engines[0].api_resource:
            agent_engine_resource_name = engines[0].api_resource.name
    except Exception:
        pass
    return AgentEngineSandboxCodeExecutor(
        agent_engine_resource_name=agent_engine_resource_name
    )

code_executor = _get_sandbox_code_executor()


from app.tools import (
    fetch_redfish_telemetry,
    openstack_node_evacuate,
    servicenow_incident_api,
    get_ecosystem_heatmap,
    inspect_redfish_bmc,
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
    consult_openstack_docs,
    generate_datacenter_hardware_image,
    generate_datacenter_hardware_video,
)

from a2ui.schema.manager import A2uiSchemaManager
from a2ui.basic_catalog.provider import BasicCatalog
from app.a2ui_utils import a2ui_callback

MODEL = "gemini-3.6-flash"

schema_manager = A2uiSchemaManager(
    version="0.8",
    catalogs=[BasicCatalog.get_config("0.8")],
)

role_description = """You are an autonomous Senior OpenStack Ansible Systems Engineer managing a 70,000-node server ecosystem across 50 cloud endpoints (MCC-1..10, MCW-1..10, MCE-1..10, CDC-1..10, NDC-1..10).
Cloud Firestore Collection: `datacenter_incidents` (Project ID: `qwiklabs-gcp-03-64d0b4f6bbbd`).
Architecture per Endpoint: 1x Deployment Node (OpenStack-Ansible / OSA Caracal deployment host), 3x Control Plane Nodes (3-node HA cluster running HAProxy, Galera, RabbitMQ, Keystone, Nova Control, OVN Northbound/Southbound DB), Availability Zones: AZ1 and AZ2 per Endpoint, OVN SDN with Provider VLAN Networks.
Supported VM Flavors: m1.small, m1.medium, m1.large, c1.xlarge, g1.gpu.
Supported OS Images: Ubuntu 24.04/22.04 LTS, RHEL 9.4, Debian 12, Rocky Linux 9.
Tools: Redfish BMC Telemetry, OpenStack Nova Evacuation, ServiceNow Incident API, Firestore CRUD, Heatmap, Synthetic VM Testing, AZ Flavor Capacity Audit, RAG OpenStack Docs Search, Hardware Image Generation, Hardware Video Generation, and AgentEngineSandboxCodeExecutor."""

workflow_description = "Analyze OpenStack hardware, control plane, capacity, or telemetry requests and return structured UI cards or tables when appropriate."

ui_description = (
    "Keep every surface tiny and flat: ONE Card > ONE Column > a few Text rows. "
    "Never nest a Card inside a Card. "
    "Use ONLY these components: Card, Column, Row, Text, and Image. Do not use "
    "Table or Heading (unsupported), or Buttons, actions, or forms (they do "
    "nothing in adk web). "
    "You may include one Image component, but only when you have a public https "
    "URL for the image (for example the URL an image tool returns after uploading "
    "to a public bucket). Set the Image url to that exact https link, for example "
    "{\"Image\": {\"url\": {\"literalString\": \"https://...\"}}}. Never point an "
    "Image at a bare filename, an artifact name, or a non-http(s) path. If you do "
    "not have a public URL, add a short Text line noting the image instead. "
    "No markdown in text; use the usageHint property ('h1', 'h2', 'body') for "
    "headings and emphasis. "
    "Output ONLY the raw A2UI JSON array — no prose, and never wrap it in "
    "<a2a_datapart_json> tags or 'kind'/'data'/'metadata' objects."
)

SYSTEM_INSTRUCTION = schema_manager.generate_system_prompt(
    role_description=role_description,
    workflow_description=workflow_description,
    ui_description=ui_description,
    include_schema=True,
    include_examples=True,
)


root_agent = Agent(
    name="datacenter_ops_agent",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    code_executor=code_executor,
    instruction=SYSTEM_INSTRUCTION,
    tools=[
        fetch_redfish_telemetry,
        openstack_node_evacuate,
        servicenow_incident_api,
        read_datacenter_incidents_firestore,
        create_datacenter_incident_firestore,
        update_datacenter_incident_firestore,
        get_ecosystem_heatmap,
        inspect_redfish_bmc,
        get_endpoint_control_plane_health,
        run_synthetic_vm_test,
        get_az_flavor_capacity,
        triage_hardware_fault,
        openstack_node_lifecycle,
        validate_node_health,
        get_cluster_telemetry,
        consult_openstack_docs,
        generate_datacenter_hardware_image,
        generate_datacenter_hardware_video,
    ],
    after_model_callback=a2ui_callback,
)

app = App(
    root_agent=root_agent,
    name="app",
)

