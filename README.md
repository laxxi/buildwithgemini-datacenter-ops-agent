# Data Center Hardware & Infrastructure Operations AI Agent

An autonomous, multi-modal infrastructure operations and hardware diagnostics AI agent built with **Google Agent Development Kit (ADK)** and **Agent Platform**. 

Designed to manage an enterprise cloud ecosystem of **70,000 server nodes across 50 regional endpoints** (`MCC-1..10`, `MCW-1..10`, `MCE-1..10`, `CDC-1..10`, `NDC-1..10`), running **OpenStack Caracal (2024.1)**, **DMTF Redfish BMC telemetry**, **OVN SDN**, and **ServiceNow Table API**.

---

## 📽️ Live Agent Demo

![Data Center Ops Agent Demo](assets/demo.gif)

---

## 🌟 Key Features

- ⚡ **DMTF Redfish REST API Telemetry**: Directly queries hardware BMCs (Dell iDRAC9, HPE iLO6, Lenovo XCC2, ASUS) for System Event Logs (SEL), thermal sensors, fan speeds, and ECC memory errors.
- 🚀 **OpenStack Nova Evacuation & Live Migration**: Automatically disables `nova-compute` on faulted hypervisors and live-migrates active tenant VMs across Availability Zones (`az1`, `az2`).
- 🎫 **ServiceNow REST Table API Integration**: Dispatches OEM hardware repairs (Dell, HPE, Lenovo) and field operations tickets in real time.
- 🔥 **Cloud Firestore Synchronization**: Persists and tracks all incident lifecycles in the `datacenter_incidents` collection.
- 🗺️ **50-Endpoint Ecosystem Heatmap**: Visualizes real-time health across 50 regional cloud endpoints and 70,000 compute hosts.
- 📚 **Serverless Vertex AI RAG Corpus**: Grounds agent responses on official OpenStack architecture, OVN SDN, and hardware operational documentation.
- 🎨 **Multi-Modal Media Generation**:
  - **Hardware Image Generation**: Generates 3D technical renderings and server rack photos using `gemini-3.1-flash-lite-image` in the `global` region.
  - **Hardware Video Generation**: Generates short video clips using Google's Omni model (`gemini-omni-flash-preview`) in the `global` region.
- 🖥️ **Agent Engine Sandbox Code Execution**: Safely runs Python scripts in an isolated sandbox powered by `AgentEngineSandboxCodeExecutor`.
- 📱 **A2UI Protocol Support**: Renders native UI cards, status badges, and data tables via `A2uiSchemaManager` (v0.8) and an `after_model_callback`.

---

## 🛠️ Google Cloud & Agent Platform Integration

| Google Cloud Tool | Description & Usage |
|---|---|
| **Vertex AI Memory Bank** | Cross-session long-term memory persisting user preferences, node histories, and operational context across conversations. |
| **Cloud Firestore** | Real-time NoSQL database storing incidents (`datacenter_incidents`) in project `qwiklabs-gcp-03-64d0b4f6bbbd`. |
| **Cloud Storage (GCS)** | Public bucket (`datacenter-ops-public-64d0b4`) serving generated hardware images and video clips. |
| **Vertex AI RAG Engine** | Serverless document retrieval grounded on OpenStack operational documentation. |
| **Gemini 3.1 Flash Lite Image** | High-speed multi-modal image generation model in the `global` region. |
| **Gemini Omni Flash Preview** | Multi-modal video generation model (`gemini-omni-flash-preview`) in the `global` region. |
| **Agent Engine Sandbox** | Secure code execution environment (`AgentEngineSandboxCodeExecutor`). |
| **A2UI Schema Manager (v0.8)** | Agent-to-User Interface renderer delivering rich UI components over A2A protocol. |

---

## 📁 Repository Structure

```
datacenter-ops-agent/
├── app/                          # Core ADK Agent implementation
│   ├── agent.py                  # Agent definition, system prompt & A2UI callback
│   ├── tools.py                  # Redfish, Nova, ServiceNow, RAG & Media tools
│   ├── a2ui_utils.py             # A2UI after_model_callback handler
│   ├── firestore_db.py           # Cloud Firestore database integration
│   └── mock_db.py                # Simulated 50-endpoint telemetry data
├── frontend/                     # Custom Web Chat Frontend
│   ├── main.py                   # FastAPI proxy talking A2A protocol to Agent Runtime
│   ├── requirements.txt          # Frontend dependencies (a2a-sdk, fastapi, uvicorn)
│   └── static/                   # Chat UI & built-in A2UI card renderer
├── assets/                       # Embedded media & documentation assets
│   └── demo.gif                  # Looping demo GIF
├── deployment/                   # Agent Platform infrastructure (Terraform)
├── pyproject.toml                # Dependencies (uv package manager)
└── agents-cli-manifest.yaml      # Manifest file
```

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
uv sync
agents-cli install
```

### 2. Run Local Chat Frontend
Launch the FastAPI A2A proxy server and web UI:
```bash
export AGENT_ENGINE_RESOURCE_NAME="projects/70957783966/locations/us-central1/reasoningEngines/8228473992659337216"
export AGENT_DIRECTORY="app"
cd frontend
uv run python main.py
```
Open **`http://localhost:8080`** in your browser to interact with the agent.

### 3. Deploy to Agent Platform
Deploy the agent to Cloud Run / Agent Runtime:
```bash
agents-cli deploy --project qwiklabs-gcp-03-64d0b4f6bbbd --region us-central1
```

---

## 📄 License
Licensed under the Apache License, Version 2.0.
