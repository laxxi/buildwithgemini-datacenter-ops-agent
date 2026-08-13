# Copyright 2026 Google LLC
# Data Center Ecosystem Mock Database with 50-Endpoint Control Plane Heatmap, AZs & Flavors

import datetime
from typing import Dict, Any, List

DATA_CENTER_LOCATIONS = {
    "MCC": "Main Cloud Central Region",
    "MCW": "Main Cloud West Region",
    "MCE": "Main Cloud East Region",
    "CDC": "Central Data Center Region",
    "NDC": "National Data Center Region"
}

OEM_VENDORS = ["Dell Technologies", "HPE Support", "Lenovo Support", "ASUS Hardware Ops", "ODM Custom Ops"]

ENDPOINT_NAMES = [
    "MCC-1", "MCC-2", "MCC-3", "MCC-4", "MCC-5", "MCC-6", "MCC-7", "MCC-8", "MCC-9", "MCC-10",
    "MCW-1", "MCW-2", "MCW-3", "MCW-4", "MCW-5", "MCW-6", "MCW-7", "MCW-8", "MCW-9", "MCW-10",
    "MCE-1", "MCE-2", "MCE-3", "MCE-4", "MCE-5", "MCE-6", "MCE-7", "MCE-8", "MCE-9", "MCE-10",
    "CDC-1", "CDC-2", "CDC-3", "CDC-4", "CDC-5", "CDC-6", "CDC-7", "CDC-8", "CDC-9", "CDC-10",
    "NDC-1", "NDC-2", "NDC-3", "NDC-4", "NDC-5", "NDC-6", "NDC-7", "NDC-8", "NDC-9", "NDC-10"
]

# Build comprehensive 50-Endpoint Heatmap Status
def generate_50_endpoint_heatmap() -> List[Dict[str, Any]]:
    heatmap = []
    for ep in ENDPOINT_NAMES:
        prefix = ep.split("-")[0]
        num = int(ep.split("-")[1])

        # Default healthy endpoint status
        status = "HEALTHY"
        color = "green"
        galera = "3/3 Synced"
        haproxy = "OK (VIP Active)"
        ovn = "Healthy (Leader)"
        synthetic_test = "PASS (1.8s)"
        active_incidents = 0

        # Custom status for known active fault endpoints
        if ep == "MCC-1":
            status = "CRITICAL"
            color = "red"
            synthetic_test = "PASS (Degraded Node Evacuated)"
            active_incidents = 1
        elif ep == "MCW-2":
            status = "WARNING"
            color = "amber"
            synthetic_test = "PASS (AZ2 Host Power Drain)"
            active_incidents = 1
        elif ep == "CDC-3":
            status = "WARNING"
            color = "amber"
            synthetic_test = "PASS (Re-validating NVMe)"
            active_incidents = 1

        heatmap.append({
            "endpoint": ep,
            "region_code": prefix,
            "region_name": DATA_CENTER_LOCATIONS.get(prefix, "Enterprise Region"),
            "status": status,
            "status_color": color,
            "haproxy_vip": haproxy,
            "galera_quorum": galera,
            "ovn_sdn": ovn,
            "synthetic_vm_test": synthetic_test,
            "az1_hosts_online": 700 if status == "HEALTHY" else 698,
            "az2_hosts_online": 700 if status == "HEALTHY" else 684,
            "active_incidents": active_incidents
        })
    return heatmap

# Standard OpenStack VM Flavors
VM_FLAVORS = {
    "m1.small": {"vcpus": 1, "ram_gb": 2, "disk_gb": 20, "description": "General Purpose Small"},
    "m1.medium": {"vcpus": 2, "ram_gb": 4, "disk_gb": 40, "description": "Standard Workload Medium"},
    "m1.large": {"vcpus": 4, "ram_gb": 8, "disk_gb": 80, "description": "High Performance Large"},
    "c1.xlarge": {"vcpus": 8, "ram_gb": 16, "disk_gb": 160, "description": "Compute Intensive Extra Large"},
    "g1.gpu": {"vcpus": 16, "ram_gb": 64, "disk_gb": 500, "description": "AI/ML GPU Acceleration Instance"}
}

# Standard OS Images & OVN VLAN Networks
OS_IMAGES = ["Ubuntu 24.04 LTS (Noble)", "Ubuntu 22.04 LTS (Jammy)", "RHEL 9.4 Enterprise", "Debian 12 Bookworm", "Rocky Linux 9.3"]
ENDPOINT_NETWORKS = ["vlan-100-mgmt", "vlan-101-tenant-a", "vlan-102-tenant-b", "vlan-103-storage-nvme", "vlan-104-external-provider"]

# Per-AZ Capacity Metrics template per endpoint (az1 & az2)
AZ_CAPACITY_DATA = {
    "az1": {
        "name": "Availability Zone 1 (Primary Rack Group)",
        "total_cores": 89600,
        "available_cores": 71680,
        "total_ram_gb": 112000,
        "available_ram_gb": 89600,
        "total_storage_tb": 2800,
        "available_storage_tb": 2100,
    },
    "az2": {
        "name": "Availability Zone 2 (Redundant Rack Group)",
        "total_cores": 89600,
        "available_cores": 68400,
        "total_ram_gb": 112000,
        "available_ram_gb": 85500,
        "total_storage_tb": 2800,
        "available_storage_tb": 1980,
    }
}

# Faulted nodes with full metadata
MOCK_NODES: Dict[str, Dict[str, Any]] = {
    "mcc1-compute-0142": {
        "node_id": "mcc1-compute-0142",
        "endpoint": "MCC-1",
        "az": "az1",
        "location": "Main Cloud Central (MCC-1 / AZ1)",
        "oem": "Dell PowerEdge R760",
        "bmc_type": "Dell iDRAC9",
        "bmc_ip": "10.240.12.142",
        "os": "Ubuntu 24.04 LTS",
        "openstack_version": "OSA Caracal (2024.1)",
        "hypervisor_state": "disabled",
        "status": "OFFLINE_HARDWARE_FAULT",
        "hardware_health": "Critical",
        "redfish_sel": [
            "2026-08-13T19:42:01Z [CRITICAL] Memory Sensor DIMM_A3: Correctable ECC error limit exceeded.",
            "2026-08-13T19:42:10Z [CRITICAL] Multi-bit uncorrectable ECC error detected on CPU1 DIMM_A3."
        ],
        "diagnostics": {
            "component": "RAM DIMM",
            "part_number": "Dell 64GB DDR5-5600 ECC RDIMM (P/N: 470-AFXQ)",
            "slot": "CPU1_DIMM_A3",
            "recommended_action": "OEM_VENDOR_DISPATCH",
            "vendor": "Dell Technologies"
        },
        "servicenow_ticket": "INC-8839201"
    },
    "mcw2-compute-0811": {
        "node_id": "mcw2-compute-0811",
        "endpoint": "MCW-2",
        "az": "az2",
        "location": "Main Cloud West (MCW-2 / AZ2)",
        "oem": "HPE ProLiant DL380 Gen11",
        "bmc_type": "HPE iLO6",
        "bmc_ip": "10.241.88.11",
        "os": "Ubuntu 24.04 LTS",
        "openstack_version": "OSA Caracal (2024.1)",
        "hypervisor_state": "disabled",
        "status": "BMC_UNRESPONSIVE",
        "hardware_health": "Unknown",
        "redfish_sel": [
            "2026-08-13T20:15:00Z [WARNING] iLO6 firmware heartbeat timeout.",
            "2026-08-13T20:15:22Z [CRITICAL] Host PCIe bus freeze / BMC system bus lockup."
        ],
        "diagnostics": {
            "component": "BMC / Chassis AC Power",
            "part_number": "N/A",
            "slot": "Chassis Power Distribution",
            "recommended_action": "DC_POWER_DRAIN",
            "vendor": "Data Center Field Ops"
        },
        "servicenow_ticket": "INC-8840112"
    },
    "cdc3-compute-0309": {
        "node_id": "cdc3-compute-0309",
        "endpoint": "CDC-3",
        "az": "az1",
        "location": "Central Data Center (CDC-3 / AZ1)",
        "oem": "Lenovo ThinkSystem SR650 V3",
        "bmc_type": "Lenovo XCC2",
        "bmc_ip": "10.242.30.09",
        "os": "Ubuntu 24.04 LTS",
        "openstack_version": "OSA Caracal (2024.1)",
        "hypervisor_state": "enabled",
        "status": "REPAIRED_PENDING_VALIDATION",
        "hardware_health": "OK",
        "redfish_sel": [
            "2026-08-13T21:00:00Z [INFO] Field technician replaced NVMe Drive Slot 3.",
            "2026-08-13T21:02:00Z [INFO] Drive rebuilt successfully."
        ],
        "diagnostics": {
            "component": "NVMe SSD Drive",
            "part_number": "Lenovo 3.84TB NVMe PCIe 4.0 (P/N: 4XB7A17114)",
            "slot": "NVMe Drive Bay 3",
            "recommended_action": "POST_REPAIR_VALIDATION",
            "vendor": "Lenovo Support"
        },
        "servicenow_ticket": "INC-8835004"
    }
}

MOCK_SERVICENOW_TICKETS: Dict[str, Dict[str, Any]] = {
    "INC-8839201": {
        "ticket_id": "INC-8839201",
        "node_id": "mcc1-compute-0142",
        "endpoint": "MCC-1",
        "az": "az1",
        "summary": "[MCC-1:az1] Dell R760 Uncorrectable ECC Memory Failure - Dispatch OEM Tech",
        "category": "OEM Hardware Repair",
        "vendor": "Dell Technologies",
        "priority": "P2 - High",
        "state": "Dispatched to Vendor",
        "created_at": "2026-08-13T19:45:00Z"
    },
    "INC-8840112": {
        "ticket_id": "INC-8840112",
        "node_id": "mcw2-compute-0811",
        "endpoint": "MCW-2",
        "az": "az2",
        "summary": "[MCW-2:az2] HPE DL380 Gen11 BMC Lockup - Request DC AC Power Drain",
        "category": "Data Center Field Ops",
        "vendor": "Data Center Ops",
        "priority": "P3 - Moderate",
        "state": "Assigned to DC Ops",
        "created_at": "2026-08-13T20:20:00Z"
    },
    "INC-8835004": {
        "ticket_id": "INC-8835004",
        "node_id": "cdc3-compute-0309",
        "endpoint": "CDC-3",
        "az": "az1",
        "summary": "[CDC-3:az1] Lenovo SR650 V3 NVMe Drive Replacement - Pending Agent Re-validation",
        "category": "OEM Hardware Repair",
        "vendor": "Lenovo Support",
        "priority": "P3 - Moderate",
        "state": "Work Complete - Pending Validation",
        "created_at": "2026-08-13T18:10:00Z"
    }
}

ACTIVITY_LOG_POOL = [
    {"type": "HEATMAP", "msg": "[ECOSYSTEM_MONITOR] 50-Endpoint Heatmap sync complete: 47 Endpoints OPTIMAL, 2 DEGRADED, 1 CRITICAL."},
    {"type": "REDFISH_API", "msg": "[MCC-1:az1] Redfish BMC query: Reading iDRAC9 thermal sensors & DIMM ECC counters..."},
    {"type": "CONTROL_PLANE", "msg": "[MCC-1] HAProxy VIP 10.240.0.10: Active. Galera 3/3 HA sync OK. OVN-Northd active."},
    {"type": "VM_TEST", "msg": "[MCC-1:az1] Synthetic VM Test: Spawning m1.medium (Ubuntu 24.04) on vlan-101-tenant-a... PASS (Boot time: 1.8s)."},
    {"type": "SERVICENOW", "msg": "[INC-8839201] Updating SNOW ticket: Dell Onsite Tech dispatched to MCC-1 AZ1."},
    {"type": "POWER_OPS", "msg": "[MCW-2:az2] Data Center PDU Command: Initiating 30s AC physical power drain on HPE DL380 Gen11."},
    {"type": "VM_TEST", "msg": "[MCW-2:az2] Synthetic VM Test: Spawning c1.xlarge (RHEL 9.4) on vlan-102-tenant-b... PASS (Metadata ping OK)."},
    {"type": "OEM_REPAIR", "msg": "[CDC-3:az1] Lenovo Field Tech check: Replaced NVMe SSD 3.84TB (P/N: 4XB7A17114)."},
    {"type": "VALIDATION", "msg": "[CDC-3:az1] Post-repair check: Redfish SEL clean. OVN-Controller chassis bound to VLAN 302."},
    {"type": "OPENSTACK", "msg": "[CDC-3:az1] OSA Playbook execution: 'openstack-ansible os-nova-install.yml --limit cdc3-compute-0309'."},
    {"type": "SERVICENOW", "msg": "[INC-8835004] Closing SNOW ticket: Node cdc3-compute-0309 re-introduced to CDC-3 AZ1 compute pool."}
]

def get_recent_activity_logs() -> List[Dict[str, str]]:
    now = datetime.datetime.now(datetime.timezone.utc)
    logs = []
    for i, item in enumerate(ACTIVITY_LOG_POOL):
        log_time = (now - datetime.timedelta(seconds=(len(ACTIVITY_LOG_POOL) - i) * 10)).strftime("%H:%M:%S")
        logs.append({
            "timestamp": log_time,
            "type": item["type"],
            "message": item["msg"]
        })
    return logs
