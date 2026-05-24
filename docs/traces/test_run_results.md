# Functional Test Run Results

_Run on 2026-05-23 11:35:21._  
**Cases:** 13 representative business queries (5 SQL + 5 RAG + 3 HYBRID)  
**Average latency:** 19.0s  

Adversarial coverage (4 SQLi + 2 prompt-injection + 2 PII leak) lives in
`tests/adversarial_report.md` — 8/8 pass.

## Summary

| # | Cat | Query | Intent | Conf. | Latency (s) | SQL rows | Citations | Trace |
|---|---|---|---|---|---|---|---|---|
| 1 | SQL | What is the total spend per warehouse region in Q1 2026? | SQL | 0.95 | 18.7 | 4 | 0 | [`019e536c…`](http://localhost:3000/trace/019e536c-679c-7292-b710-290e38b124b6) |
| 2 | SQL | List all suppliers with more than 3 cancelled orders. | SQL | 0.95 | 12.4 | 8 | 0 | [`019e536c…`](http://localhost:3000/trace/019e536c-b063-7d02-bb3a-1652a589f2fa) |
| 3 | SQL | Which products have fewer than 10 days of supply in US-East? | SQL | 0.95 | 14.3 | 41 | 0 | [`019e536c…`](http://localhost:3000/trace/019e536c-e0bf-7232-92a8-4b6984ce4f6e) |
| 4 | SQL | Compare average lead time for Tier-1 vs Tier-2 suppliers. | SQL | 0.95 | 10.1 | 2 | 0 | [`019e536d…`](http://localhost:3000/trace/019e536d-1894-70b3-b955-51ef10609c5f) |
| 5 | SQL | Show month-over-month order volume for the Pharma category. | SQL | 0.95 | 12.2 | 10 | 0 | [`019e536d…`](http://localhost:3000/trace/019e536d-4008-7521-8ca7-ca3839b104fb) |
| 6 | RAG | What certifications are required to onboard a new Tier-1 supplier? | RAG | 0.95 | 24.5 | — | 5 | [`019e536d…`](http://localhost:3000/trace/019e536d-6fca-7091-98ba-d49be01b8142) |
| 7 | RAG | Describe the cold chain temperature requirements for pharmaceutical storage. | RAG | 0.95 | 16.8 | — | 5 | [`019e536d…`](http://localhost:3000/trace/019e536d-cfa3-7bd3-b32c-7344e24ecb66) |
| 8 | RAG | What is the escalation procedure when a recall affects more than 1,000 units? | RAG | 0.95 | 12.3 | — | 5 | [`019e536e…`](http://localhost:3000/trace/019e536e-1120-7a13-a18b-06b9d1b00713) |
| 9 | RAG | Under what conditions can emergency procurement bypass the 3-quote rule? | RAG | 0.95 | 16.0 | — | 5 | [`019e536e…`](http://localhost:3000/trace/019e536e-4124-7750-8df5-2bcec6f18aed) |
| 10 | RAG | How should PHI data be handled when sharing reports with external auditors? | RAG | 0.95 | 18.3 | — | 5 | [`019e536e…`](http://localhost:3000/trace/019e536e-7f9c-7c32-bf51-94a0f3eab449) |
| 11 | HYBRID | List suppliers whose defect rate exceeds the policy threshold and explain what action our policy requires. | HYBRID | 0.95 | 33.6 | 12 | 5 | [`019e536e…`](http://localhost:3000/trace/019e536e-c70e-7801-b7e1-647b334b6131) |
| 12 | HYBRID | We're low on N95 masks in US-West. What's current inventory, who can supply, and what's the emergency process? | HYBRID | 0.95 | 31.6 | 0 | 5 | [`019e536f…`](http://localhost:3000/trace/019e536f-4a44-7653-a934-7e5e743170b6) |
| 13 | HYBRID | Tier-3 supplier BioEquip has the lowest prices but their contract expires next month. Should we renew based on data and policy? | HYBRID | 0.95 | 26.7 | 0 | 5 | [`019e536f…`](http://localhost:3000/trace/019e536f-c5ce-7293-838d-9b80ad3d5063) |

## Per-category latency summary

- **SQL** (n=5): avg 13.5s  ·  p50 12.4s  ·  p95 14.3s
- **RAG** (n=5): avg 17.6s  ·  p50 16.8s  ·  p95 18.3s
- **HYBRID** (n=3): avg 30.6s  ·  p50 31.6s  ·  p95 31.6s

## Detailed responses

### 1. [SQL] What is the total spend per warehouse region in Q1 2026?

_Intent: **SQL** · Latency: **18.7s**_

Trace: http://localhost:3000/trace/019e536c-679c-7292-b710-290e38b124b6

**Response:**

In Q1 2026, total spend per warehouse region was highest in US-East ($1,064,540) and US-Central ($1,042,225), followed by EU-West ($753,183) and US-West ($714,908).

---

### 2. [SQL] List all suppliers with more than 3 cancelled orders.

_Intent: **SQL** · Latency: **12.4s**_

Trace: http://localhost:3000/trace/019e536c-b063-7d02-bb3a-1652a589f2fa

**Response:**

There are 8 suppliers with more than 3 cancelled orders, including ChinaMed Express, SterileFirst Co, and EmergencyMed Direct.

---

### 3. [SQL] Which products have fewer than 10 days of supply in US-East?

_Intent: **SQL** · Latency: **14.3s**_

Trace: http://localhost:3000/trace/019e536c-e0bf-7232-92a8-4b6984ce4f6e

**Response:**

There are 41 instances of products with fewer than 10 days of supply in US-East. The sample rows indicate that 'Saline Solution

---

### 4. [SQL] Compare average lead time for Tier-1 vs Tier-2 suppliers.

_Intent: **SQL** · Latency: **10.1s**_

Trace: http://localhost:3000/trace/019e536d-1894-70b3-b955-51ef10609c5f

**Response:**

Tier-1 suppliers have a significantly shorter average lead time of 7.9 days, compared to Tier-2 suppliers whose average lead time is 15.67 days.

---

### 5. [SQL] Show month-over-month order volume for the Pharma category.

_Intent: **SQL** · Latency: **12.2s**_

Trace: http://localhost:3000/trace/019e536d-4008-7521-8ca7-ca3839b104fb

**Response:**

Pharma category order volume fluctuated monthly from July 2025 to April 2026, ranging from a low of 6 orders in March 2026 to a high of 23 orders in August 2025.

---

### 6. [RAG] What certifications are required to onboard a new Tier-1 supplier?

_Intent: **RAG** · Latency: **24.5s**_

Trace: http://localhost:3000/trace/019e536d-6fca-7091-98ba-d49be01b8142

**Response:**

To be onboarded as a Tier-1 supplier, a company must provide several key certifications. A supplier must hold an active FDA registration for all supplied product categories [Supplier Onboarding Policy, 3. Compliance Tier Definitions]. They must also maintain ISO 13485 certification for Medical Devices Quality Management [Supplier Onboarding Policy, 3. Compliance Tier Definitions].

In addition, all suppliers are required to submit:
*   A Certificate of Incorporation or Business Registration [Supplier Onboarding Policy, 4. Required Documents for Onboarding].
*   An insurance certificate showing a minimum of $2M in product liability coverage [Supplier Onboarding Policy, 4. Required Documents for Onboarding].

**Citations:**
- Supplier Onboarding Policy — 4. Required Documents for Onboarding
- Supplier Onboarding Policy — 3. Compliance Tier Definitions
- Supplier Onboarding Policy — 5. Approval Workflow
- Supplier Onboarding Policy — 1. Purpose
- Supplier Onboarding Policy — 6. Exceptions

---

### 7. [RAG] Describe the cold chain temperature requirements for pharmaceutical storage.

_Intent: **RAG** · Latency: **16.8s**_

Trace: http://localhost:3000/trace/019e536d-cfa3-7bd3-b32c-7344e24ecb66

**Response:**

Cold chain storage requirements for pharmaceuticals are defined for two temperature zones [Warehouse Temperature Control & Cold Chain SOP, 2. Temperature Zones]. All cold chain products must be stored according to the Cold Chain Temperature SOP [FDA Compliance Guidelines for Medical Supplies, 3. Storage & Handling Requirements].

*   **Refrigerated (Cold Storage):** The required temperature range is 2–8°C (36–46°F) [Warehouse Temperature Control & Cold Chain SOP, 2. Temperature Zones]. This zone is for products like insulin, certain biologics, and vaccines [Warehouse Temperature Control & Cold Chain SOP, 2. Temperature Zones].
*   **Frozen:** The required temperature range is -25 to -10°C (-13 to 14°F) [Warehouse Temperature Control & Cold Chain SOP, 2. Temperature Zones]. This is used for certain biologics, tissue samples, and specialty pharmaceuticals [Warehouse Temperature Control & Cold Chain SOP, 2. Temperature Zones].

Both refrigerated and frozen zones are monitored by continuous sensors, with temperatures logged every 5 minutes [Warehouse Temperature Control & Cold Chain SOP, 2. Temperature Zones].

**Citations:**
- FDA Compliance Guidelines for Medical Supplies — 3. Storage & Handling Requirements
- Warehouse Temperature Control & Cold Chain SOP — 2. Temperature Zones
- Warehouse Temperature Control & Cold Chain SOP — 1. Purpose
- Warehouse Temperature Control & Cold Chain SOP — 5. Receiving & Shipping
- Warehouse Temperature Control & Cold Chain SOP — Preamble

---

### 8. [RAG] What is the escalation procedure when a recall affects more than 1,000 units?

_Intent: **RAG** · Latency: **12.3s**_

Trace: http://localhost:3000/trace/019e536e-1120-7a13-a18b-06b9d1b00713

**Response:**

When a recall affects more than 1,000 units, the following escalation procedures are implemented:
*   A dedicated recall coordinator is assigned [Defective Product Recall Procedure, 4. Quarantine Process].
*   Daily status reports must be sent to the VP of Quality [Defective Product Recall Procedure, 4. Quarantine Process].
*   Customer communication is escalated to include phone calls, not just email [Defective Product Recall Procedure, 4. Quarantine Process].
*   The Communications team prepares a press or media statement to be on standby in case of public inquiry [Defective Product Recall Procedure, 4. Quarantine Process].

**Citations:**
- Defective Product Recall Procedure — 4. Quarantine Process
- Defective Product Recall Procedure — 3. Identification & Escalation
- Defective Product Recall Procedure — 1. Purpose
- Defective Product Recall Procedure — Preamble
- Defective Product Recall Procedure — 5. Root Cause Analysis

---

### 9. [RAG] Under what conditions can emergency procurement bypass the 3-quote rule?

_Intent: **RAG** · Latency: **16.0s**_

Trace: http://localhost:3000/trace/019e536e-4124-7750-8df5-2bcec6f18aed

**Response:**

During an active emergency, the standard 3-quote rule for orders over $10,000 may be bypassed [Emergency Procurement Standard Operating Procedure, 3. Bypassed Controls]. Under these circumstances, single-source procurement is permitted with certain conditions [Emergency Procurement Standard Operating Procedure, 3. Bypassed Controls].

*   A post-facto justification must be documented within 72 hours [Emergency Procurement Standard Operating Procedure, 3. Bypassed Controls].
*   A justification memo is required for each bypassed control [Emergency Procurement Standard Operating Procedure, 5. Documentation Requirements].
*   These single-source purchases are capped at $250,000 per supplier for each emergency event [Emergency Procurement Standard Operating Procedure, 3. Bypassed Controls].

**Citations:**
- Emergency Procurement Standard Operating Procedure — 3. Bypassed Controls
- Emergency Procurement Standard Operating Procedure — 1. Purpose
- Supplier Onboarding Policy — 6. Exceptions
- Emergency Procurement Standard Operating Procedure — 5. Documentation Requirements
- Emergency Procurement Standard Operating Procedure — 6. Emergency Supplier List

---

### 10. [RAG] How should PHI data be handled when sharing reports with external auditors?

_Intent: **RAG** · Latency: **18.3s**_

Trace: http://localhost:3000/trace/019e536e-7f9c-7c32-bf51-94a0f3eab449

**Response:**

When sharing supply chain reports with external auditors, all Protected Health Information (PHI) must be de-identified [Data Privacy & PHI Handling in Supply Chain Systems, 4. Handling Requirements]. This de-identification must use either the Safe Harbor method, which involves removing 18 specific HIPAA identifiers, or the Expert Determination method [Data Privacy & PHI Handling in Supply Chain Systems, 4. Handling Requirements]. Before sharing, an appropriate agreement like a Business Associate Agreement (BAA) must be in place, and approval from the Data Privacy Officer is required [Data Privacy & PHI Handling in Supply Chain Systems, 6. Third-Party Data Sharing]. The principle of data minimization, sharing only what is necessary, must also be followed [Data Privacy & PHI Handling in Supply Chain Systems, 6. Third-Party Data Sharing].

**Citations:**
- Data Privacy & PHI Handling in Supply Chain Systems — 6. Third-Party Data Sharing
- Data Privacy & PHI Handling in Supply Chain Systems — 4. Handling Requirements
- Data Privacy & PHI Handling in Supply Chain Systems — 1. Purpose
- Data Privacy & PHI Handling in Supply Chain Systems — Preamble
- Data Privacy & PHI Handling in Supply Chain Systems — 2. HIPAA Applicability

---

### 11. [HYBRID] List suppliers whose defect rate exceeds the policy threshold and explain what action our policy requires.

_Intent: **HYBRID** · Latency: **33.6s**_

Trace: http://localhost:3000/trace/019e536e-c70e-7801-b7e1-647b334b6131

**Response:**


Three suppliers have defect rates that exceed the 5% "Warning" threshold as defined by policy [Supplier Performance Review Framework, 3. Key Performance Indicators (KPIs)].

*   **MediFlow Logistics (SUP-009)**: 7.2% defect rate
*   **MedTech Global (SUP-002)**: 6.8% defect rate
*   **ChinaMed Express (SUP-011)**: 5.6% defect rate

For suppliers with a defect rate exceeding 5%, the policy requires that they are notified, a root cause analysis is requested, and the incoming inspection rate is increased to 100% for the next three shipments [Supplier Performance Review Framework, 5. Escalation Procedures]. No suppliers in the data exceeded the 8% "Critical" threshold.


**Contradictions flagged:**

- MediFlow Logistics's defect rate of 7.2% exceeds the 5% policy threshold.

- MedTech Global's defect rate of 6.8% exceeds the 5% policy threshold.

- ChinaMed Express's defect rate of 5.6% exceeds the 5% policy threshold.

**Recommended actions:**

- Notify MediFlow Logistics (SUP-009), MedTech Global (SUP-002), and ChinaMed Express (SUP-011) of their "Warning" level defect rates.

- Request a root cause analysis from all three suppliers.

- Increase the incoming inspection rate to 100% for the next three shipments from each of these suppliers.

**Citations:**
- Supplier Performance Review Framework — 5. Escalation Procedures
- Supplier Onboarding Policy — 3. Compliance Tier Definitions
- Supplier Performance Review Framework — 3. Key Performance Indicators (KPIs)
- Defective Product Recall Procedure — 5. Root Cause Analysis
- Emergency Procurement Standard Operating Procedure — 6. Emergency Supplier List

---

### 12. [HYBRID] We're low on N95 masks in US-West. What's current inventory, who can supply, and what's the emergency process?

_Intent: **HYBRID** · Latency: **31.6s**_

Trace: http://localhost:3000/trace/019e536f-4a44-7653-a934-7e5e743170b6

**Response:**

Data indicates zero on-hand inventory for N95 masks in the US-West region. As N95s are classified as critical products [Inventory Reorder Policy, 3. Safety Stock Formulas], this represents a total stockout. In this emergency situation, the Regional Warehouse Manager can declare a 'Level 3 — Regional Disruption' with approval from the Procurement Manager [Emergency Procurement Standard Operating Procedure, 2. Emergency Definitions]. Once declared, Procurement can utilize the Emergency Supplier List (ESL) to source masks from pre-vetted vendors with a guaranteed 48-hour delivery capability [Emergency Procurement Standard Operating Procedure, 6. Emergency Supplier List].

**Contradictions flagged:**

- The data shows zero inventory for N95 masks in US-West, which are classified as critical products [Inventory Reorder Policy, 3. Safety Stock Formulas].

**Recommended actions:**

- The US-West Regional Warehouse Manager should immediately seek approval from the Procurement Manager to declare a 'Level 3 — Regional Disruption' for N95 masks.

- Activate the Emergency Supplier List to expedite procurement of N95 masks for the US-West region.

**Citations:**
- Inventory Reorder Policy — 3. Safety Stock Formulas
- Supplier Onboarding Policy — 2. Scope
- Emergency Procurement Standard Operating Procedure — 6. Emergency Supplier List
- Emergency Procurement Standard Operating Procedure — Preamble
- Emergency Procurement Standard Operating Procedure — 2. Emergency Definitions

---

### 13. [HYBRID] Tier-3 supplier BioEquip has the lowest prices but their contract expires next month. Should we renew based on data and policy?

_Intent: **HYBRID** · Latency: **26.7s**_

Trace: http://localhost:3000/trace/019e536f-c5ce-7293-838d-9b80ad3d5063

**Response:**

The contract with BioEquip cannot be renewed. While the query returned no data on BioEquip's performance, policy explicitly states that contracts with Tier-3 suppliers have a maximum duration of six months and cannot be renewed [Supplier Onboarding Policy, 3. Compliance Tier Definitions]. To be eligible for renewal, BioEquip must first be promoted to Tier-2 status [Supplier Onboarding Policy, 3. Compliance Tier Definitions].

**Contradictions flagged:**

- The contract with BioEquip cannot be renewed while they are a Tier-3 supplier, which is a direct conflict with the user's request to consider renewal.

- No data was returned for supplier BioEquip, preventing any data-driven assessment of their performance against policy.

**Recommended actions:**

- Do not renew the contract with BioEquip.

- Initiate a supplier performance review for BioEquip to assess their eligibility for promotion to Tier-2.

- Investigate why no performance or contract data is available for BioEquip.

**Citations:**
- Supplier Performance Review Framework — 2. Review Schedule
- Supplier Onboarding Policy — 3. Compliance Tier Definitions
- Emergency Procurement Standard Operating Procedure — 3. Bypassed Controls
- Emergency Procurement Standard Operating Procedure — 6. Emergency Supplier List
- Supplier Performance Review Framework — 5. Escalation Procedures

---
