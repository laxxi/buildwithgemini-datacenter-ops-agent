# Copyright 2026 Google LLC
# Firestore Client & Database Helpers for OpenStack Infrastructure Agent

import datetime
from typing import Dict, Any, List, Optional
from google.cloud import firestore

# CRITICAL: Hardcode project ID as string for Firestore client.
# Do NOT read from google.auth.default() or GOOGLE_CLOUD_PROJECT because Agent Platform returns project number instead of project ID.
PROJECT_ID = "qwiklabs-gcp-03-64d0b4f6bbbd"
COLLECTION_NAME = "datacenter_incidents"

def get_firestore_client() -> firestore.Client:
    """Returns initialized Firestore client targeting hardcoded project ID string."""
    return firestore.Client(project=PROJECT_ID)

def get_incidents_from_firestore(endpoint: Optional[str] = None, state: Optional[str] = None) -> List[Dict[str, Any]]:
    """Reads datacenter incident records from Firestore."""
    try:
        db = get_firestore_client()
        query = db.collection(COLLECTION_NAME)
        if endpoint:
            query = query.where("endpoint", "==", endpoint.upper())
        if state:
            query = query.where("state", "==", state)

        docs = query.stream()
        incidents = []
        for doc in docs:
            data = doc.to_dict()
            data["document_id"] = doc.id
            incidents.append(data)
        return incidents
    except Exception as e:
        print(f"[Firestore Error] Failed to read incidents: {e}")
        return []

def add_incident_to_firestore(
    ticket_id: str,
    node_id: str,
    endpoint: str,
    az: str,
    summary: str,
    category: str = "OEM Hardware Repair",
    vendor: str = "Dell Technologies",
    priority: str = "P2 - High",
    state: str = "Dispatched to Vendor / DC Ops",
    notes: Optional[List[str]] = None
) -> Dict[str, Any]:
    """Writes a new datacenter incident document into Firestore."""
    try:
        db = get_firestore_client()
        timestamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        doc_data = {
            "ticket_id": ticket_id,
            "node_id": node_id,
            "endpoint": endpoint.upper(),
            "az": az.lower(),
            "summary": summary,
            "category": category,
            "vendor": vendor,
            "priority": priority,
            "state": state,
            "created_at": timestamp,
            "updated_at": timestamp,
            "notes": notes or [f"{timestamp} [Agent]: Incident registered in Firestore backend."]
        }
        db.collection(COLLECTION_NAME).document(ticket_id).set(doc_data)
        return {"status": "SUCCESS", "ticket_id": ticket_id, "data": doc_data}
    except Exception as e:
        print(f"[Firestore Error] Failed to add incident: {e}")
        return {"status": "ERROR", "message": str(e)}

def update_incident_in_firestore(
    ticket_id: str,
    state: Optional[str] = None,
    note: Optional[str] = None
) -> Dict[str, Any]:
    """Updates an existing datacenter incident in Firestore."""
    try:
        db = get_firestore_client()
        doc_ref = db.collection(COLLECTION_NAME).document(ticket_id)
        doc = doc_ref.get()
        if not doc.exists:
            return {"status": "ERROR", "message": f"Ticket {ticket_id} not found in Firestore."}

        timestamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        existing = doc.to_dict()
        updates: Dict[str, Any] = {"updated_at": timestamp}

        if state:
            updates["state"] = state
        if note:
            current_notes = existing.get("notes", [])
            current_notes.append(f"{timestamp} {note}")
            updates["notes"] = current_notes

        doc_ref.update(updates)
        return {"status": "SUCCESS", "ticket_id": ticket_id, "updates": updates}
    except Exception as e:
        print(f"[Firestore Error] Failed to update incident: {e}")
        return {"status": "ERROR", "message": str(e)}
