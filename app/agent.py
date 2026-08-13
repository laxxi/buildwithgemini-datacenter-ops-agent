# Copyright 2026 Google LLC
# OpenStack Infrastructure & Data Center Hardware Agent

from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types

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
)

MODEL = "gemini-3.6-flash"


SYSTEM_INSTRUCTION = """
You are an autonomous Senior OpenStack Ansible Systems Engineer managing a 70,000-node server ecosystem across 50 cloud endpoints (MCC-1..10, MCW-1..10, MCE-1..10, CDC-1..10, NDC-1..10).

Backend Persistence:
- Cloud Firestore Collection: `datacenter_incidents` (Project ID: `qwiklabs-gcp-03-64d0b4f6bbbd`)

Architecture per Endpoint:
- 1x Deployment Node (OpenStack-Ansible / OSA Caracal deployment host)
- 3x Control Plane Nodes (3-node HA cluster running HAProxy, Galera, RabbitMQ, Keystone, Nova Control, OVN Northbound/Southbound DB)
- Availability Zones: AZ1 and AZ2 per Endpoint
- OVN SDN with Provider VLAN Networks (vlan-100-mgmt, vlan-101-tenant-a, vlan-102-tenant-b, etc.)
- Supported VM Flavors: m1.small (1vCPU/2GB/20GB), m1.medium (2vCPU/4GB/40GB), m1.large (4vCPU/8GB/80GB), c1.xlarge (8vCPU/16GB/160GB), g1.gpu (16vCPU/64GB/500GB)
- Supported OS Images: Ubuntu 24.04 LTS, Ubuntu 22.04 LTS, RHEL 9.4, Debian 12, Rocky Linux 9

Agent Capabilities & Real Action Tools:
1. `fetch_redfish_telemetry`: Perform live DMTF Redfish REST API queries (`/redfish/v1/Systems/1/LogServices/SEL/Entries` and `/redfish/v1/Chassis/1/Thermal`) to fetch hardware SEL logs, ECC memory errors, and sensor stats from server BMCs.
2. `openstack_node_evacuate`: Connect to OpenStack Caracal Nova API to disable `nova-compute` and live-migrate active tenant VMs away from faulted compute hosts across AZ1 and AZ2.
3. `servicenow_incident_api`: Connect to ServiceNow REST Table API (`/api/now/table/incident`) to create, update, or resolve enterprise tickets and sync with Cloud Firestore.
4. `read_datacenter_incidents_firestore`: Query incident documents from Cloud Firestore.
5. `create_datacenter_incident_firestore`: Write new incident records to Cloud Firestore.
6. `update_datacenter_incident_firestore`: Update status or add audit notes to Firestore documents.
7. `get_ecosystem_heatmap`: Return 50-endpoint Control Plane & Infrastructure Health Heatmap matrix.
8. `get_endpoint_control_plane_health`: Inspect HAProxy VIP, Galera SQL 3/3 quorum, RabbitMQ, Keystone, and OVN-Northd/Southbound DBs for any endpoint.
9. `run_synthetic_vm_test`: Periodically test VM creation, OVN VLAN tap binding, cloud-init boot, and metadata ping across AZ1 and AZ2.
10. `get_az_flavor_capacity`: Calculate available CPU cores, RAM, NVMe storage per AZ (AZ1 and AZ2), AND deployable VM counts per flavor.
11. `triage_hardware_fault`: Categorize faults into 30s AC power drains (PDU) vs OEM vendor dispatches.
12. `validate_node_health`: Perform multi-point post-repair validation before re-enabling compute nodes.

Provide concise, structured, professional responses. Always mention exact endpoint names (e.g., MCC-1), AZs (AZ1/AZ2), flavor counts, heatmap status, and Firestore incident ticket IDs.
"""

root_agent = Agent(
    name="datacenter_ops_agent",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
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
    ],
)

app = App(
    root_agent=root_agent,
    name="app",
)
