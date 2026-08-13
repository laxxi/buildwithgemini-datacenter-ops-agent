# Copyright 2026 Google LLC
# Firestore Seed Script for OpenStack Data Center Infrastructure Agent

import datetime
from google.cloud import firestore

# CRITICAL: Hardcode project ID string as required.
PROJECT_ID = "qwiklabs-gcp-03-64d0b4f6bbbd"
COLLECTION_NAME = "datacenter_incidents"

SEED_INCIDENTS = [
    {
        "ticket_id": "INC-8839201",
        "node_id": "mcc1-compute-0142",
        "endpoint": "MCC-1",
        "az": "az1",
        "summary": "[MCC-1:az1] Dell R760 Uncorrectable ECC Memory Failure - Dispatch OEM Tech",
        "category": "OEM Hardware Repair",
        "vendor": "Dell Technologies",
        "priority": "P2 - High",
        "state": "Dispatched to Vendor",
        "created_at": "2026-08-13T19:45:00Z",
        "updated_at": "2026-08-13T20:10:00Z",
        "notes": [
            "2026-08-13T19:45:00Z [Agent]: Redfish SEL detected DIMM_A3 uncorrectable ECC error on Dell R760.",
            "2026-08-13T20:10:00Z [Dell Support]: Dispatched field engineer with replacement 64GB DDR5 RDIMM."
        ]
    },
    {
        "ticket_id": "INC-8840112",
        "node_id": "mcw2-compute-0811",
        "endpoint": "MCW-2",
        "az": "az2",
        "summary": "[MCW-2:az2] HPE DL380 Gen11 BMC Lockup - Request DC AC Power Drain",
        "category": "Data Center Field Ops",
        "vendor": "Data Center Ops",
        "priority": "P3 - Moderate",
        "state": "Assigned to DC Ops",
        "created_at": "2026-08-13T20:20:00Z",
        "updated_at": "2026-08-13T20:25:00Z",
        "notes": [
            "2026-08-13T20:20:00Z [Agent]: HPE iLO6 heartbeat timeout. Scheduled 30s PDU AC power cycle.",
            "2026-08-13T20:25:00Z [DC Ops]: Work order queued for Smart PDU port 14 power drain."
        ]
    },
    {
        "ticket_id": "INC-8835004",
        "node_id": "cdc3-compute-0309",
        "endpoint": "CDC-3",
        "az": "az1",
        "summary": "[CDC-3:az1] Lenovo SR650 V3 NVMe Drive Replacement - Pending Agent Re-validation",
        "category": "OEM Hardware Repair",
        "vendor": "Lenovo Support",
        "priority": "P3 - Moderate",
        "state": "Work Complete - Pending Validation",
        "created_at": "2026-08-13T18:10:00Z",
        "updated_at": "2026-08-13T21:05:00Z",
        "notes": [
            "2026-08-13T18:10:00Z [Agent]: Predictive NVMe failure flagged on Lenovo SR650 V3 Drive Bay 3.",
            "2026-08-13T21:05:00Z [Lenovo Tech]: Replaced 3.84TB NVMe SSD. Awaiting agent post-repair check."
        ]
    },
    {
        "ticket_id": "INC-8851099",
        "node_id": "mce4-compute-0012",
        "endpoint": "MCE-4",
        "az": "az1",
        "summary": "[MCE-4:az1] ASUS ESC8000 GPU Node Thermal Throttle Warning",
        "category": "Hardware Diagnostics",
        "vendor": "ASUS Hardware Ops",
        "priority": "P3 - Moderate",
        "state": "Monitoring Thermal Sensors",
        "created_at": "2026-08-13T21:30:00Z",
        "updated_at": "2026-08-13T21:30:00Z",
        "notes": [
            "2026-08-13T21:30:00Z [Agent]: Thermal sensor reading 82C on GPU 2. Fan speed increased to 100%."
        ]
    }
]

def seed():
    print(f"Connecting to Firestore using project ID: '{PROJECT_ID}'...")
    db = firestore.Client(project=PROJECT_ID)
    collection_ref = db.collection(COLLECTION_NAME)

    for incident in SEED_INCIDENTS:
        doc_id = incident["ticket_id"]
        collection_ref.document(doc_id).set(incident)
        print(f"Seeded document '{doc_id}' into Firestore collection '{COLLECTION_NAME}'.")

    print("Firestore seeding complete!")

if __name__ == "__main__":
    seed()
