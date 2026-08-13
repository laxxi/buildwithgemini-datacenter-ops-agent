# Copyright 2026 Google LLC
# Script to generate PDF document for OpenStack Infrastructure Architecture & Operations

import os
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

pdf_path = "someopenstackdocument.pdf"
doc = SimpleDocTemplate(pdf_path, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
styles = getSampleStyleSheet()

title_style = ParagraphStyle(
    'TitleStyle',
    parent=styles['Heading1'],
    fontName='Helvetica-Bold',
    fontSize=18,
    leading=22,
    textColor=colors.HexColor('#0f172a'),
    spaceAfter=12
)

heading_style = ParagraphStyle(
    'HeadingStyle',
    parent=styles['Heading2'],
    fontName='Helvetica-Bold',
    fontSize=13,
    leading=16,
    textColor=colors.HexColor('#1e3a8a'),
    spaceBefore=10,
    spaceAfter=6
)

body_style = ParagraphStyle(
    'BodyStyle',
    parent=styles['Normal'],
    fontName='Helvetica',
    fontSize=10,
    leading=14,
    textColor=colors.HexColor('#334155'),
    spaceAfter=8
)

story = []

story.append(Paragraph("OpenStack Caracal Global Infrastructure & Operational Guide", title_style))
story.append(Paragraph("<b>Document Version:</b> 2026.1 | <b>Classification:</b> Internal Operations Standard", body_style))
story.append(Spacer(1, 10))

story.append(Paragraph("1. Infrastructure Architecture & Topology", heading_style))
story.append(Paragraph(
    "This document defines the architectural guidelines and operational procedures for the global OpenStack ecosystem. "
    "The environment consists of 70,000 physical compute servers distributed across 50 regional endpoints. "
    "Endpoints follow the standard naming convention: Main Cloud Central (MCC-1 to MCC-10), Main Cloud West (MCW-1 to MCW-10), "
    "Main Cloud East (MCE-1 to MCE-10), Central Data Center (CDC-1 to CDC-10), and National Data Center (NDC-1 to NDC-10). "
    "Each endpoint operates OpenStack Caracal (2024.1) deployed on Ubuntu 24.04 LTS via OpenStack-Ansible (OSA).",
    body_style
))

story.append(Paragraph("2. Control Plane & Network Fabric", heading_style))
story.append(Paragraph(
    "Each endpoint control plane comprises a 3-node high-availability cluster running HAProxy for load balancing VIPs, "
    "a Galera MariaDB 3/3 quorum cluster, and OVN (Open Virtual Network) SDN controllers with VLAN tagging. "
    "High availability requires all 3 control plane nodes to maintain Galera state synchronization and active HAProxy VIP bindings. "
    "Synthetic VM deployment tests run periodically on each endpoint across Availability Zones (AZ1 and AZ2) to verify "
    "Nova API response times, Neutron OVN port binding, and metadata service connectivity.",
    body_style
))

story.append(Paragraph("3. Hardware Management & Redfish Telemetry", heading_style))
story.append(Paragraph(
    "Physical compute nodes are equipped with IPMI/Redfish Out-of-Band (OOB) BMC controllers (Dell iDRAC9, HPE iLO6, Lenovo XClarity). "
    "Redfish REST endpoints are queried for SEL (System Event Logs), thermal sensor diagnostics, and memory ECC counters. "
    "When a hardware fault is detected, the automated systems engineer agent drains compute workloads, live-migrates tenant VMs "
    "to healthy nodes in the same or alternate availability zone, executes a PDU AC power cycle, and dispatches an OEM vendor "
    "field technician via ServiceNow Table REST API integration.",
    body_style
))

story.append(Paragraph("4. VM Flavors & Capacity Limits", heading_style))
story.append(Paragraph(
    "Each endpoint provides standard compute flavors: m1.small (1 vCPU, 2GB RAM, 20GB disk), m1.medium (2 vCPU, 4GB RAM, 40GB disk), "
    "m1.large (4 vCPU, 8GB RAM, 80GB disk), c1.xlarge (8 vCPU, 16GB RAM, 160GB disk), and g1.gpu (16 vCPU, 64GB RAM, 500GB disk). "
    "Deployable VM capacity per availability zone is constrained primarily by RAM allocation limits (1.5:1 overcommit ratio) "
    "and OVN network tenant VLAN capacity.",
    body_style
))

doc.build(story)
print(f"Generated {pdf_path} successfully.")
