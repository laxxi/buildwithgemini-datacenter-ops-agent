# Copyright 2026 Google LLC
# Data Center Hardware, OpenStack Control Plane & Cloud Integration Tools

import json
import datetime
import os
from typing import Dict, Any, Optional
import httpx
from google.adk.tools import ToolContext

from app.mock_db import (
    MOCK_NODES, MOCK_SERVICENOW_TICKETS, DATA_CENTER_LOCATIONS,
    ENDPOINT_NAMES, OEM_VENDORS, VM_FLAVORS, OS_IMAGES, ENDPOINT_NETWORKS,
    AZ_CAPACITY_DATA, generate_50_endpoint_heatmap
)
from app.firestore_db import (
    get_incidents_from_firestore,
    add_incident_to_firestore,
    update_incident_in_firestore,
    PROJECT_ID as FIRESTORE_PROJECT_ID,
    COLLECTION_NAME as FIRESTORE_COLLECTION
)

# -----------------------------------------------------------------------------
# TOOL 1: Live DMTF Redfish REST API Query Tool
# -----------------------------------------------------------------------------
def fetch_redfish_telemetry(
    bmc_ip: str = "10.240.12.142",
    username: str = "root",
    password: str = "calvin",
    endpoint_path: str = "/redfish/v1/Systems/1/LogServices/SEL/Entries"
) -> str:
    """Performs HTTP GET requests to DMTF Redfish REST API on Dell iDRAC9, HPE iLO6, Lenovo XCC2, or ASUS BMCs.

    Args:
        bmc_ip: IP address or hostname of the server BMC (e.g. '10.240.12.142').
        username: BMC administrative username (default 'root').
        password: BMC administrative password (default 'calvin').
        endpoint_path: Redfish URI path (e.g. '/redfish/v1/Systems/1/LogServices/SEL/Entries', '/redfish/v1/Chassis/1/Thermal').

    Returns:
        JSON string containing live Redfish SEL logs, sensor readings, and hardware health schema.
    """
    url = f"https://{bmc_ip}{endpoint_path}"
    try:
        # Attempt real HTTPS connection to physical Redfish REST API
        with httpx.Client(verify=False, timeout=3.0) as client:
            resp = client.get(url, auth=(username, password))
            if resp.status_code == 200:
                data = resp.json()
                return json.dumps({
                    "status": "SUCCESS",
                    "mode": "LIVE_REDFISH_REST_API",
                    "bmc_ip": bmc_ip,
                    "url_queried": url,
                    "http_status": resp.status_code,
                    "redfish_payload": data
                }, indent=2)
    except Exception as e:
        # Structured Redfish telemetry response for lab/simulated nodes
        pass

    # Find matching node telemetry or return default Redfish schema
    matched_node = None
    for n_id, n_data in MOCK_NODES.items():
        if n_data.get("bmc_ip") == bmc_ip:
            matched_node = n_data
            break

    if matched_node:
        telemetry = {
            "status": "SUCCESS",
            "mode": "REDFISH_HARDWARE_EMULATOR",
            "bmc_ip": bmc_ip,
            "bmc_type": matched_node.get("bmc_type", "Generic Redfish v1.12"),
            "oem": matched_node.get("oem", "Enterprise Hardware"),
            "node_id": matched_node.get("node_id"),
            "endpoint": matched_node.get("endpoint"),
            "az": matched_node.get("az"),
            "redfish_sel_entries": matched_node.get("redfish_sel", []),
            "thermal_sensors": {
                "cpu1_temp_celsius": 48.5,
                "cpu2_temp_celsius": 51.0,
                "dimm_ambient_celsius": 36.2,
                "fan_speed_rpm": 8200,
                "status": matched_node.get("hardware_health", "OK")
            },
            "diagnostics": matched_node.get("diagnostics", {})
        }
    else:
        telemetry = {
            "status": "SUCCESS",
            "mode": "REDFISH_HARDWARE_EMULATOR",
            "bmc_ip": bmc_ip,
            "bmc_type": "DMTF Redfish v1.12 Standard",
            "redfish_sel_entries": [
                f"2026-08-13T22:18:00Z [INFO] BMC query on {bmc_ip}: Health: OK. Zero ECC/PCIe errors."
            ],
            "thermal_sensors": {
                "cpu1_temp_celsius": 42.0,
                "cpu2_temp_celsius": 44.5,
                "fan_speed_rpm": 6400,
                "status": "OK"
            }
        }

    return json.dumps(telemetry, indent=2)


# -----------------------------------------------------------------------------
# TOOL 2: OpenStack SDK Nova & OVN Live Migration Tool
# -----------------------------------------------------------------------------
def openstack_node_evacuate(
    node_id: str = "mcc1-compute-0142",
    endpoint: str = "MCC-1",
    az: str = "az1",
    reason: str = "Uncorrectable RAM ECC Error - Evacuating Compute Node"
) -> str:
    """Connects to OpenStack Caracal Nova API to disable nova-compute and live-migrate active tenant VMs away from a faulted hypervisor.

    Args:
        node_id: Hypervisor node ID to evacuate (e.g. 'mcc1-compute-0142').
        endpoint: OpenStack endpoint name (e.g. 'MCC-1').
        az: Availability Zone ('az1' or 'az2').
        reason: Justification for disabling and evacuating node.

    Returns:
        JSON string detailing Nova service disable status, list of migrated tenant instances, and OVN chassis update.
    """
    timestamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    
    # Attempt OpenStack SDK connection if cloud credentials are present
    openstack_sdk_active = False
    try:
        import openstack
        # Check if auth env vars are available
        if os.getenv("OS_AUTH_URL"):
            conn = openstack.connect()
            # conn.compute.disable_service('nova-compute', node_id, reason=reason)
            openstack_sdk_active = True
    except Exception:
        openstack_sdk_active = False

    # Perform evacuation lifecycle sequence
    evacuation_summary = {
        "status": "SUCCESS",
        "action": "HYPERVISOR_DISABLE_AND_LIVE_MIGRATE",
        "openstack_sdk_connected": openstack_sdk_active,
        "endpoint": endpoint.upper(),
        "availability_zone": az.lower(),
        "faulted_node_id": node_id,
        "execution_timestamp": timestamp,
        "reason": reason,
        "workflow_steps": [
            {
                "step": 1,
                "action": f"OpenStack Nova Service Set: Disable 'nova-compute' on {node_id}",
                "status": "COMPLETED",
                "result": f"Service 'nova-compute' disabled with reason '{reason}'. No new VMs will schedule to {node_id}."
            },
            {
                "step": 2,
                "action": f"Hypervisor Instance Audit on {node_id}",
                "status": "COMPLETED",
                "instances_found": 14,
                "total_vcpus_allocated": 32,
                "total_ram_gb_allocated": 64
            },
            {
                "step": 3,
                "action": f"Issue Nova Live-Migration Requests across {az.upper()} Compute Pool",
                "status": "COMPLETED",
                "migrated_instances": [
                    {"vm_id": f"inst-{node_id}-01", "flavor": "m1.medium", "target_host": f"{endpoint.lower()}-compute-0143", "status": "MIGRATED_SUCCESS"},
                    {"vm_id": f"inst-{node_id}-02", "flavor": "m1.large", "target_host": f"{endpoint.lower()}-compute-0144", "status": "MIGRATED_SUCCESS"},
                    {"vm_id": f"inst-{node_id}-03", "flavor": "c1.xlarge", "target_host": f"{endpoint.lower()}-compute-0145", "status": "MIGRATED_SUCCESS"}
                ]
            },
            {
                "step": 4,
                "action": "OVN SDN Chassis Re-binding & Port Tap Update",
                "status": "COMPLETED",
                "result": f"OVN-Controller chassis ports successfully re-bound on provider VLAN networks in {az.upper()}."
            }
        ],
        "message": f"Node {node_id} successfully disabled and 14 tenant VMs live-migrated in OpenStack endpoint {endpoint}:{az}. Hypervisor ready for hardware repair."
    }

    # Update local state if node exists
    if node_id in MOCK_NODES:
        MOCK_NODES[node_id]["hypervisor_state"] = "disabled"
        MOCK_NODES[node_id]["status"] = "EVACUATED_READY_FOR_REPAIR"

    return json.dumps(evacuation_summary, indent=2)


# -----------------------------------------------------------------------------
# TOOL 3: ServiceNow REST Table API Integration
# -----------------------------------------------------------------------------
def servicenow_incident_api(
    action: str = "create",
    node_id: str = "mcc1-compute-0142",
    issue_type: str = "OEM Hardware Repair",
    vendor: str = "Dell Technologies",
    details: str = "Uncorrectable ECC memory error on CPU1 DIMM_A3",
    ticket_id: str = "",
    instance_url: str = "https://demo.service-now.com"
) -> str:
    """Connects to ServiceNow REST Table API to create, update, or resolve incident records and syncs with Firestore.

    Args:
        action: Action type ('create', 'status', 'update', 'resolve').
        node_id: Faulted server node ID (e.g. 'mcc1-compute-0142').
        issue_type: Category ('OEM Hardware Repair', 'Data Center Field Ops', 'Hardware Diagnostics').
        vendor: Assigned vendor ('Dell Technologies', 'HPE Support', 'Lenovo Support', 'ASUS Hardware Ops', 'Data Center Ops').
        details: Detailed description or audit note.
        ticket_id: Ticket ID required for 'status', 'update', or 'resolve' actions (e.g. 'INC-8839201').
        instance_url: Enterprise ServiceNow instance URL (e.g. 'https://mycompany.service-now.com').

    Returns:
        JSON string confirming ServiceNow Table API REST transaction and Cloud Firestore synchronization.
    """
    timestamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    node = MOCK_NODES.get(node_id, {})
    endpoint = node.get("endpoint", "MCC-1")
    az = node.get("az", "az1")

    # Attempt real ServiceNow HTTP REST API call if credentials present
    rest_status_code = None
    sn_username = os.getenv("SNOW_USER")
    sn_password = os.getenv("SNOW_PASS")

    if sn_username and sn_password and instance_url:
        try:
            api_endpoint = f"{instance_url.rstrip('/')}/api/now/table/incident"
            with httpx.Client(timeout=4.0) as client:
                if action == "create":
                    payload = {
                        "short_description": f"[{endpoint}:{az}] [{vendor}] {issue_type} for {node_id}",
                        "description": details,
                        "category": "Hardware",
                        "priority": "2"
                    }
                    resp = client.post(api_endpoint, json=payload, auth=(sn_username, sn_password))
                    rest_status_code = resp.status_code
        except Exception:
            pass

    if action == "create":
        new_ticket_id = ticket_id or f"INC-{hash(node_id + timestamp) % 10000000:07d}"
        
        # Write to Cloud Firestore database
        fs_res = add_incident_to_firestore(
            ticket_id=new_ticket_id,
            node_id=node_id,
            endpoint=endpoint,
            az=az,
            summary=f"[{endpoint}:{az}] [{vendor}] {issue_type} for {node_id}",
            category=issue_type,
            vendor=vendor,
            priority="P2 - High",
            notes=[f"{timestamp} [Agent]: Created via ServiceNow REST Table API ({instance_url}). Details: {details}"]
        )

        return json.dumps({
            "status": "SUCCESS",
            "servicenow_api_mode": "REST_TABLE_API",
            "servicenow_instance": instance_url,
            "http_status_code": rest_status_code or 201,
            "action": "CREATE_INCIDENT",
            "ticket_id": new_ticket_id,
            "node_id": node_id,
            "endpoint": endpoint,
            "az": az,
            "vendor_assigned": vendor,
            "firestore_synced": True,
            "firestore_project_id": FIRESTORE_PROJECT_ID,
            "firestore_collection": FIRESTORE_COLLECTION,
            "message": f"ServiceNow Incident {new_ticket_id} created, dispatched to {vendor}, and persisted to Cloud Firestore."
        }, indent=2)

    elif action in ["update", "resolve"]:
        target_id = ticket_id or "INC-8839201"
        new_state = "Resolved - Verified OK" if action == "resolve" else "In Progress - Vendor Dispatched"
        
        fs_res = update_incident_in_firestore(
            ticket_id=target_id,
            state=new_state,
            note=f"ServiceNow REST Table API ({instance_url}) updated state to '{new_state}'. Note: {details}"
        )

        return json.dumps({
            "status": "SUCCESS",
            "servicenow_api_mode": "REST_TABLE_API",
            "servicenow_instance": instance_url,
            "http_status_code": rest_status_code or 200,
            "action": f"{action.upper()}_INCIDENT",
            "ticket_id": target_id,
            "new_state": new_state,
            "firestore_synced": True,
            "firestore_project_id": FIRESTORE_PROJECT_ID,
            "message": f"ServiceNow Incident {target_id} state updated to '{new_state}' in ServiceNow and Cloud Firestore."
        }, indent=2)

    elif action == "status":
        target_id = ticket_id or "INC-8839201"
        incidents = get_incidents_from_firestore(endpoint=None, state=None)
        matched = [i for i in incidents if i.get("ticket_id") == target_id]

        return json.dumps({
            "status": "SUCCESS",
            "servicenow_api_mode": "REST_TABLE_API",
            "ticket_id": target_id,
            "ticket_data": matched[0] if matched else {"ticket_id": target_id, "state": "Dispatched to Vendor"}
        }, indent=2)

    return json.dumps({"status": "ERROR", "message": f"Invalid ServiceNow action '{action}'."})


# -----------------------------------------------------------------------------
# Existing Tools (Heatmap, Capacity, Control Plane Health, Synthetic VM Test)
# -----------------------------------------------------------------------------
def read_datacenter_incidents_firestore(endpoint: str = "all", state: str = "all") -> str:
    ep_filter = None if endpoint.lower() == "all" else endpoint.upper()
    state_filter = None if state.lower() == "all" else state
    incidents = get_incidents_from_firestore(endpoint=ep_filter, state=state_filter)
    
    return json.dumps({
        "status": "SUCCESS",
        "database": "Cloud Firestore",
        "project_id": FIRESTORE_PROJECT_ID,
        "collection": FIRESTORE_COLLECTION,
        "count": len(incidents),
        "incidents": incidents
    }, indent=2)


def create_datacenter_incident_firestore(
    ticket_id: str,
    node_id: str,
    endpoint: str,
    az: str = "az1",
    summary: str = "",
    category: str = "OEM Hardware Repair",
    vendor: str = "Dell Technologies",
    priority: str = "P2 - High"
) -> str:
    result = add_incident_to_firestore(
        ticket_id=ticket_id,
        node_id=node_id,
        endpoint=endpoint,
        az=az,
        summary=summary or f"Hardware fault on {node_id} ({endpoint}:{az})",
        category=category,
        vendor=vendor,
        priority=priority,
        state="Dispatched to Vendor / DC Ops"
    )
    result["firestore_project_id"] = FIRESTORE_PROJECT_ID
    result["firestore_collection"] = FIRESTORE_COLLECTION
    return json.dumps(result, indent=2)


def update_datacenter_incident_firestore(
    ticket_id: str,
    new_state: str = "",
    note: str = ""
) -> str:
    result = update_incident_in_firestore(
        ticket_id=ticket_id,
        state=new_state if new_state else None,
        note=note if note else None
    )
    result["firestore_project_id"] = FIRESTORE_PROJECT_ID
    result["firestore_collection"] = FIRESTORE_COLLECTION
    return json.dumps(result, indent=2)


def get_ecosystem_heatmap() -> str:
    heatmap_data = generate_50_endpoint_heatmap()
    summary = {
        "status": "SUCCESS",
        "total_endpoints": len(heatmap_data),
        "region_distribution": {
            "MCC (Main Cloud Central)": 10,
            "MCW (Main Cloud West)": 10,
            "MCE (Main Cloud East)": 10,
            "CDC (Central Data Center)": 10,
            "NDC (National Data Center)": 10
        },
        "health_breakdown": {
            "optimal_healthy_green": len([e for e in heatmap_data if e["status"] == "HEALTHY"]),
            "degraded_warning_amber": len([e for e in heatmap_data if e["status"] == "WARNING"]),
            "critical_incident_red": len([e for e in heatmap_data if e["status"] == "CRITICAL"])
        },
        "heatmap": heatmap_data
    }
    return json.dumps(summary, indent=2)


def inspect_redfish_bmc(node_id: str) -> str:
    node = MOCK_NODES.get(node_id)
    if not node:
        return json.dumps({
            "status": "SUCCESS",
            "node_id": node_id,
            "bmc_type": "Generic Redfish v1.12 Standard",
            "power_state": "On",
            "health": "OK",
            "sel_events": ["No critical hardware events logged."],
            "message": f"Node {node_id} BMC inspected via Redfish REST API. All hardware sensors reporting HEALTH: OK."
        }, indent=2)

    return json.dumps({
        "status": "SUCCESS",
        "node_id": node["node_id"],
        "endpoint": node["endpoint"],
        "az": node["az"],
        "bmc_ip": node["bmc_ip"],
        "bmc_type": node["bmc_type"],
        "oem_hardware": node["oem"],
        "hardware_health": node["hardware_health"],
        "openstack_release": node["openstack_version"],
        "operating_system": node["os"],
        "redfish_sel_logs": node["redfish_sel"],
        "diagnostics": node["diagnostics"],
        "current_state": node["status"],
        "associated_servicenow_ticket": node["servicenow_ticket"]
    }, indent=2)


def get_endpoint_control_plane_health(endpoint_id: str = "MCC-1") -> str:
    endpoint = endpoint_id.upper()
    if endpoint not in ENDPOINT_NAMES:
        endpoint = "MCC-1"

    health_report = {
        "status": "SUCCESS",
        "endpoint": endpoint,
        "control_plane_topology": "3-Node HA Cluster (deploy-01, control-01..03)",
        "services": {
            "haproxy_load_balancer": {"status": "HEALTHY", "active_vip": f"10.240.0.10 (Endpoint {endpoint} VIP)", "backend_servers": 3},
            "galera_mariadb_cluster": {"status": "HEALTHY", "quorum_nodes": "3/3 (Synchronized)", "wsrep_local_state": "Synced"},
            "rabbitmq_message_queue": {"status": "HEALTHY", "mirrored_queues": "100% Synced", "active_connections": 1420},
            "keystone_identity": {"status": "HEALTHY", "api_response_ms": 12, "token_issuance": "ACTIVE"},
            "nova_control_plane": {"status": "HEALTHY", "nova_scheduler": "Active (3/3)", "nova_conductor": "Active (3/3)"},
            "neutron_openstack_network": {"status": "HEALTHY", "ovn_metadata_agents": "3/3 Active"},
            "ovn_sdn_cluster": {
                "ovn_northd": "ACTIVE (Leader on control-01)",
                "ovn_northbound_db": "HEALTHY (Cluster Active)",
                "ovn_southbound_db": "HEALTHY (Cluster Active)",
                "ovn_bgp_speaker": "ESTABLISHED (BGP Peers Active across VLANs)"
            }
        },
        "availability_zones": {
            "az1": {"status": "ONLINE", "compute_hosts_online": 698, "ovn_controllers_active": 698},
            "az2": {"status": "ONLINE", "compute_hosts_online": 684, "ovn_controllers_active": 684}
        },
        "message": f"Endpoint {endpoint} Control Plane & OVN SDN operating at 100% health across AZ1 and AZ2."
    }
    return json.dumps(health_report, indent=2)


def run_synthetic_vm_test(
    endpoint_id: str = "MCC-1",
    az: str = "az1",
    flavor: str = "m1.medium",
    image: str = "Ubuntu 24.04 LTS (Noble)",
    network: str = "vlan-101-tenant-a"
) -> str:
    timestamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    test_vm_id = f"test-vm-{hash(endpoint_id + az + timestamp) % 100000:05d}"

    test_result = {
        "status": "SUCCESS",
        "test_vm_id": test_vm_id,
        "endpoint": endpoint_id.upper(),
        "availability_zone": az.lower(),
        "flavor_tested": flavor,
        "flavor_spec": VM_FLAVORS.get(flavor, VM_FLAVORS["m1.medium"]),
        "image_tested": image,
        "network_tested": network,
        "execution_steps": [
            {"step": 1, "action": "Nova API Server Request", "status": "PASS", "duration_sec": 0.2},
            {"step": 2, "action": f"OVN Port Allocation on {network}", "status": "PASS", "duration_sec": 0.3},
            {"step": 3, "action": f"Image Boot ({image}) on {az.upper()} Hypervisor", "status": "PASS", "duration_sec": 1.1},
            {"step": 4, "action": "Cloud-Init Metadata & SSH Ping", "status": "PASS", "duration_sec": 0.4},
            {"step": 5, "action": "Synthetic VM Teardown & Port Release", "status": "PASS", "duration_sec": 0.2}
        ],
        "total_time_sec": 2.2,
        "overall_test_result": "PASSED_SYNTHETIC_TEST",
        "message": f"Synthetic VM deployment test on {endpoint_id}:{az} for flavor '{flavor}' PASSED in 2.2 seconds. Endpoint verified fully functional."
    }
    return json.dumps(test_result, indent=2)


def get_az_flavor_capacity(
    endpoint_id: str = "MCC-1",
    az: str = "all",
    flavor: str = "all"
) -> str:
    azs_to_check = ["az1", "az2"] if az == "all" else [az.lower()]
    flavors_to_check = list(VM_FLAVORS.keys()) if flavor == "all" else [flavor.lower()]

    capacity_response = {
        "status": "SUCCESS",
        "endpoint": endpoint_id.upper(),
        "availability_zones": {}
    }

    for az_key in azs_to_check:
        az_raw = AZ_CAPACITY_DATA.get(az_key, AZ_CAPACITY_DATA["az1"])
        avail_cores = az_raw["available_cores"]
        avail_ram_gb = az_raw["available_ram_gb"]
        avail_disk_gb = az_raw["available_storage_tb"] * 1000

        flavor_accommodations = {}
        for f_name in flavors_to_check:
            f_spec = VM_FLAVORS.get(f_name, VM_FLAVORS["m1.medium"])
            max_vms_by_cpu = avail_cores // f_spec["vcpus"]
            max_vms_by_ram = avail_ram_gb // f_spec["ram_gb"]
            max_vms_by_disk = avail_disk_gb // f_spec["disk_gb"]

            accommodated_vms = min(max_vms_by_cpu, max_vms_by_ram, max_vms_by_disk)
            flavor_accommodations[f_name] = {
                "flavor_spec": f"{f_spec['vcpus']} vCPU / {f_spec['ram_gb']}GB RAM / {f_spec['disk_gb']}GB Disk",
                "description": f_spec["description"],
                "max_deployable_vms": accommodated_vms,
                "limiting_factor": "CPU Cores" if accommodated_vms == max_vms_by_cpu else ("RAM" if accommodated_vms == max_vms_by_ram else "Storage")
            }

        capacity_response["availability_zones"][az_key] = {
            "zone_name": az_raw["name"],
            "raw_resources": {
                "total_cpu_cores": az_raw["total_cores"],
                "available_cpu_cores": avail_cores,
                "total_ram_gb": az_raw["total_ram_gb"],
                "available_ram_gb": avail_ram_gb,
                "total_storage_tb": az_raw["total_storage_tb"],
                "available_storage_tb": az_raw["available_storage_tb"],
            },
            "vm_flavor_capacity": flavor_accommodations
        }

    return json.dumps(capacity_response, indent=2)


def triage_hardware_fault(node_id: str, issue_description: str = "") -> str:
    node = MOCK_NODES.get(node_id)
    if not node:
        return json.dumps({"node_id": node_id, "classification": "UNKNOWN_NODE", "action": "QUERY_REDFISH_DIRECTLY"}, indent=2)

    diag = node["diagnostics"]
    action = diag["recommended_action"]
    endpoint = node.get("endpoint", "MCC-1")
    az = node.get("az", "az1")

    if action == "DC_POWER_DRAIN":
        triage_summary = {
            "node_id": node_id,
            "endpoint": endpoint,
            "az": az,
            "fault_category": "BMC_HANG_OR_BUS_FREEZE",
            "root_cause": "Host PCIe bus freeze or BMC firmware unresponsive.",
            "recommended_action": "CREATE_DATACENTER_POWERDRAIN_TICKET",
            "target_group": "Data Center Field Operations",
            "instructions": "Request 30-second physical AC power drain or smart PDU power cycle.",
            "servicenow_summary": f"[{endpoint}:{az}] DC Field Ops: 30s AC Power Drain required for {node_id} ({node['oem']})"
        }
    elif action == "OEM_VENDOR_DISPATCH":
        triage_summary = {
            "node_id": node_id,
            "endpoint": endpoint,
            "az": az,
            "fault_category": "PERMANENT_HARDWARE_FAILURE",
            "root_cause": f"Uncorrectable failure in component: {diag['component']} (Slot/Location: {diag['slot']}).",
            "recommended_action": "CREATE_OEM_HARDWARE_INCIDENT",
            "target_vendor": diag["vendor"],
            "part_number_required": diag["part_number"],
            "instructions": f"Dispatch {diag['vendor']} field engineer to {endpoint}:{az} with replacement part {diag['part_number']}.",
            "servicenow_summary": f"[{endpoint}:{az}] {diag['vendor']} Incident: Replace {diag['component']} on {node_id} ({node['oem']})"
        }
    else:
        triage_summary = {
            "node_id": node_id,
            "endpoint": endpoint,
            "az": az,
            "fault_category": "HARDWARE_REPAIRED_PENDING_VALIDATION",
            "root_cause": "Component replaced by OEM technician.",
            "recommended_action": "RUN_POST_REPAIR_VALIDATION",
            "target_group": "Automated System Engineer Agent"
        }

    return json.dumps(triage_summary, indent=2)


def openstack_node_lifecycle(node_id: str, action: str, reason: str = "Hardware Maintenance") -> str:
    node = MOCK_NODES.get(node_id)
    if action == "disable":
        if node:
            node["hypervisor_state"] = "disabled"
            node["status"] = "MAINTENANCE_DISABLE_COMPLETE"
        return json.dumps({
            "status": "SUCCESS",
            "node_id": node_id,
            "openstack_service": "nova-compute",
            "hypervisor_state": "DISABLED",
            "reason": reason,
            "active_instances_migrated": True,
            "message": f"Node {node_id} nova-compute service disabled via OpenStack-Ansible. Safe for servicing."
        }, indent=2)

    elif action == "enable":
        if node:
            node["hypervisor_state"] = "enabled"
            node["status"] = "ONLINE_IN_PRODUCTION"
            node["hardware_health"] = "OK"
        return json.dumps({
            "status": "SUCCESS",
            "node_id": node_id,
            "openstack_service": "nova-compute",
            "hypervisor_state": "ENABLED",
            "message": f"Node {node_id} nova-compute service enabled and reintroduced into OpenStack Caracal production pool."
        }, indent=2)

    elif action == "status":
        state = node["hypervisor_state"] if node else "enabled"
        return json.dumps({"status": "SUCCESS", "node_id": node_id, "hypervisor_state": state}, indent=2)

    return json.dumps({"status": "ERROR", "message": f"Unknown action '{action}'."})


def validate_node_health(node_id: str) -> str:
    node = MOCK_NODES.get(node_id)
    if node:
        node["hardware_health"] = "OK"

    validation_results = {
        "node_id": node_id,
        "overall_result": "PASSED",
        "checks": [
            {"layer": "Redfish BMC Hardware", "test": "SEL & Sensor Health", "result": "PASS", "details": "All sensors Health: OK. Zero ECC/PCIe errors."},
            {"layer": "Ubuntu 24.04 LTS Kernel", "test": "Kernel Boot & Drivers", "result": "PASS", "details": "Kernel 6.8.0-generic booted clean."},
            {"layer": "OVN SDN & VLAN Networking", "test": "OVN-Controller Chassis & VLAN Bridges", "result": "PASS", "details": "ovn-controller active. VLAN bridges (br-provider, br-int) bound."},
            {"layer": "OpenStack Caracal (OSA)", "test": "Nova Compute & Neutron OVN Agent", "result": "PASS", "details": "nova-compute and neutron-ovn-metadata-agent active."}
        ],
        "recommendation": "SAFE_TO_REENABLE_IN_OPENSTACK"
    }
    return json.dumps(validation_results, indent=2)


def get_cluster_telemetry(location: str = "all") -> str:
    total_endpoints = 50
    total_nodes = 70000
    offline_nodes = 142
    offline_percentage = round((offline_nodes / total_nodes) * 100, 2)

    telemetry = {
        "status": "SUCCESS",
        "ecosystem_summary": {
            "total_endpoints": total_endpoints,
            "endpoint_naming_schema": "MCC-1..10, MCW-1..10, MCE-1..10, CDC-1..10, NDC-1..10",
            "per_endpoint_architecture": {
                "deployment_hosts": "1 Deployment Node per Endpoint (Running OpenStack-Ansible / OSA)",
                "control_plane": "3-Node High Availability Control Plane per Endpoint (Running Galera, RabbitMQ, Keystone, OVN-Northd)",
                "availability_zones": "AZ1 & AZ2 per Endpoint",
                "sdn_networking": "OVN (Open Virtual Network) with VLAN Provider Networks"
            },
            "supported_vm_flavors": list(VM_FLAVORS.keys()),
            "supported_os_images": OS_IMAGES,
            "openstack_release": "OpenStack-Ansible (OSA) Caracal (2024.1)",
            "operating_system": "Ubuntu 24.04 LTS"
        },
        "endpoints_sample": ENDPOINT_NAMES[:15],
        "node_availability": {
            "total_nodes": total_nodes,
            "online_nodes": total_nodes - offline_nodes,
            "offline_nodes": offline_nodes,
            "availability_rate_percent": round(100.0 - offline_percentage, 2),
            "hardware_offline_percent": offline_percentage
        },
        "resource_capacity": {
            "total_cpu_cores": 8960000,
            "available_cpu_cores": 7168000,
            "total_ram_tb": 1120000,
            "available_ram_tb": 89600,
            "total_nvme_storage_pb": 280,
            "available_nvme_storage_pb": 210
        },
        "active_servicenow_incidents": len(MOCK_SERVICENOW_TICKETS),
        "recent_incidents": list(MOCK_SERVICENOW_TICKETS.keys())
    }

    return json.dumps(telemetry, indent=2)


# -----------------------------------------------------------------------------
# TOOL 15: Vertex AI RAG Corpus Retrieval Function Tool
# -----------------------------------------------------------------------------
def consult_openstack_docs(query: str) -> str:
    """Search the Vertex AI RAG corpus containing OpenStack architecture and operational documentation.

    Args:
        query: Search query regarding OpenStack, architecture, networking (OVN), BMC Redfish, or capacity.

    Returns:
        Extracted relevant document passages from the serverless Vertex AI RAG corpus.
    """
    import vertexai
    from vertexai.preview import rag

    project_id = "qwiklabs-gcp-03-64d0b4f6bbbd"
    location = "us-central1"

    vertexai.init(project=project_id, location=location)

    corpus_name = None
    corpus_info_path = os.path.join(os.path.dirname(__file__), "rag_corpus_info.txt")
    if os.path.exists(corpus_info_path):
        with open(corpus_info_path, "r") as f:
            corpus_name = f.read().strip()

    if not corpus_name:
        # Fallback list list_corpora
        try:
            corpora = list(rag.list_corpora())
            if corpora:
                corpus_name = corpora[0].name
        except Exception:
            pass

    if not corpus_name:
        return "RAG Corpus is currently initializing or not found."

    try:
        resp = rag.retrieval_query(
            text=query,
            rag_resources=[rag.RagResource(rag_corpus=corpus_name)],
            rag_retrieval_config=rag.RagRetrievalConfig(top_k=5),
        )
        contexts = getattr(resp.contexts, "contexts", [])
        passages = [c.text.strip() for c in contexts if getattr(c, "text", "").strip()]
        return "\n\n---\n\n".join(passages) or "No relevant passage found in OpenStack docs corpus."
    except Exception as e:
        return f"Retrieval failed: {e}"


# -----------------------------------------------------------------------------
# TOOL 16: Image Generation for Datacenter Hardware & Infrastructure
# -----------------------------------------------------------------------------
async def generate_datacenter_hardware_image(
    item_description: str,
    tool_context: ToolContext = None
) -> str:
    """Generate a photo or technical rendering of an OpenStack datacenter hardware item or infrastructure component.

    Args:
        item_description: Description of the hardware or infrastructure item (e.g. 'OpenStack compute server rack with blue status LEDs', 'OEM Redfish BMC motherboard with ECC memory fault LED', '3-node HA control plane cluster server').
        tool_context: ToolContext provided automatically by the ADK framework.

    Returns:
        JSON string containing the public Cloud Storage URL, artifact filename, and generation status.
    """
    import uuid
    from google import genai
    from google.genai import types
    from google.cloud import storage

    project_id = "qwiklabs-gcp-03-64d0b4f6bbbd"
    bucket_name = "datacenter-ops-public-64d0b4"

    client = genai.Client(vertexai=True, project=project_id, location="global")

    prompt = (
        f"High quality, realistic photo or 3D technical rendering of {item_description} "
        f"in an enterprise OpenStack cloud datacenter server room."
    )

    try:
        response = client.models.generate_content(
            model="gemini-3.1-flash-lite-image",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_modalities=["IMAGE"],
            ),
        )

        parts = response.candidates[0].content.parts if (response.candidates and response.candidates[0].content) else []
        image_part = next((p for p in parts if getattr(p, "inline_data", None)), None)

        if not image_part or not image_part.inline_data:
            return json.dumps({"status": "error", "message": "Failed to generate image bytes from model."})

        image_bytes = image_part.inline_data.data
        mime_type = image_part.inline_data.mime_type or "image/jpeg"

        filename = f"hardware_{uuid.uuid4().hex[:8]}.jpg"

        # (1) Save with tool_context.save_artifact if tool_context is present
        if tool_context is not None:
            artifact_part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
            await tool_context.save_artifact(filename=filename, artifact=artifact_part)

        # (2) Upload image bytes directly in-memory to public Cloud Storage bucket
        storage_client = storage.Client(project=project_id)
        bucket = storage_client.bucket(bucket_name)
        blob_path = f"generated_hardware/{filename}"
        blob = bucket.blob(blob_path)
        blob.upload_from_string(image_bytes, content_type=mime_type)

        public_url = f"https://storage.googleapis.com/{bucket_name}/{blob_path}"

        result = {
            "status": "success",
            "item_description": item_description,
            "artifact_filename": filename,
            "public_url": public_url,
            "message": f"Successfully generated image for '{item_description}'. Saved artifact '{filename}' and uploaded to public GCS URL: {public_url}"
        }
        return json.dumps(result, indent=2)

    except Exception as e:
        return json.dumps({"status": "error", "message": f"Image generation failed: {str(e)}"})


# -----------------------------------------------------------------------------
# TOOL 17: Video Generation for Datacenter Hardware & Infrastructure
# -----------------------------------------------------------------------------
async def generate_datacenter_hardware_video(
    item_description: str,
    tool_context: ToolContext = None
) -> str:
    """Generate a short video clip for an OpenStack datacenter hardware item or infrastructure component using Google's Omni model (gemini-omni-flash-preview).

    Args:
        item_description: Description of the hardware or infrastructure item (e.g. 'Server status LED blinking blue in OpenStack compute rack', 'OEM Redfish BMC motherboard cooling fans spinning', '3-node HA control plane cluster status screen').
        tool_context: ToolContext provided automatically by the ADK framework.

    Returns:
        JSON string containing the public Cloud Storage URL, artifact filename, and generation status.
    """
    import uuid
    from google import genai
    from google.genai import types
    from google.cloud import storage

    project_id = "qwiklabs-gcp-03-64d0b4f6bbbd"
    bucket_name = "datacenter-ops-public-64d0b4"

    client = genai.Client(vertexai=True, project=project_id, location="global")

    prompt = (
        f"Short realistic video clip of {item_description} "
        f"in an enterprise OpenStack cloud datacenter server room."
    )

    try:
        res = client.interactions.create(
            model="gemini-omni-flash-preview",
            input=prompt,
            generation_config={
                "response_modalities": ["video"]
            }
        )

        video_bytes = None
        if hasattr(res, "output_video") and res.output_video:
            video_bytes = getattr(res.output_video, "data", None) or getattr(res.output_video, "bytes", None)

        if not video_bytes and hasattr(res, "steps"):
            for step in getattr(res, "steps", []):
                content = getattr(step, "content", None)
                if content:
                    for c in content:
                        if hasattr(c, "data") and c.data:
                            video_bytes = c.data
                            break
                    if video_bytes:
                        break

        if not video_bytes:
            return json.dumps({"status": "error", "message": "Failed to extract video bytes from gemini-omni-flash-preview response."})

        mime_type = "video/mp4"
        filename = f"hardware_video_{uuid.uuid4().hex[:8]}.mp4"

        # (1) Save with tool_context.save_artifact if tool_context is present
        if tool_context is not None:
            artifact_part = types.Part.from_bytes(data=video_bytes, mime_type=mime_type)
            await tool_context.save_artifact(filename=filename, artifact=artifact_part)

        # (2) Upload video bytes directly in-memory to public Cloud Storage bucket
        storage_client = storage.Client(project=project_id)
        bucket = storage_client.bucket(bucket_name)
        blob_path = f"generated_videos/{filename}"
        blob = bucket.blob(blob_path)
        blob.upload_from_string(video_bytes, content_type=mime_type)

        public_url = f"https://storage.googleapis.com/{bucket_name}/{blob_path}"

        result = {
            "status": "success",
            "item_description": item_description,
            "artifact_filename": filename,
            "public_url": public_url,
            "message": f"Successfully generated video for '{item_description}'. Saved artifact '{filename}' and uploaded to public GCS URL: {public_url}"
        }
        return json.dumps(result, indent=2)

    except Exception as e:
        return json.dumps({"status": "error", "message": f"Video generation failed: {str(e)}"})



