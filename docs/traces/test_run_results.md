# Functional Test Run Results

_Run on 2026-05-24 20:28:00._  
**Cases:** 13 representative business queries (5 SQL + 5 RAG + 3 HYBRID)  
**Average latency:** 19.0s  

Adversarial coverage (4 SQLi + 2 prompt-injection + 2 PII leak) lives in
`tests/adversarial_report.md` — 8/8 pass.

## Summary

| # | Cat | Query | Intent | Conf. | Latency (s) | SQL rows | Citations | Trace |
|---|---|---|---|---|---|---|---|---|
| 1 | SQL | What is the total spend per warehouse region in Q1 2026? | SQL | 0.95 | 19.7 | 4 | 0 | [`019e5a7a…`](http://localhost:3000/trace/019e5a7a-6af7-7d42-b3da-69facb189694) |
| 2 | SQL | List all suppliers with more than 3 cancelled orders. | SQL | 0.95 | 10.3 | 8 | 0 | [`019e5a7a…`](http://localhost:3000/trace/019e5a7a-b7d1-7002-9877-f017fdb60108) |
| 3 | SQL | Which products have fewer than 10 days of supply in US-East? | SQL | 0.95 | 13.5 | 1 | 0 | [`019e5a7a…`](http://localhost:3000/trace/019e5a7a-dfe4-7550-851f-c265909ef31c) |
| 4 | SQL | Compare average lead time for Tier-1 vs Tier-2 suppliers. | SQL | 0.95 | 10.5 | 2 | 0 | [`019e5a7b…`](http://localhost:3000/trace/019e5a7b-149b-7d43-adec-39b1e1083c7d) |
| 5 | SQL | Show month-over-month order volume for the Pharma category. | SQL | 0.95 | 11.0 | 10 | 0 | [`019e5a7b…`](http://localhost:3000/trace/019e5a7b-3d8e-7ae2-a5c5-39b48dd507db) |
| 6 | RAG | What certifications are required to onboard a new Tier-1 supplier? | RAG | 0.95 | 23.9 | — | 5 | [`019e5a7b…`](http://localhost:3000/trace/019e5a7b-6882-7842-9923-6d0a748abf5f) |
| 7 | RAG | Describe the cold chain temperature requirements for pharmaceutical storage. | RAG | 0.95 | 17.4 | — | 5 | [`019e5a7b…`](http://localhost:3000/trace/019e5a7b-c600-7be3-8f43-94cf880dda45) |
| 8 | RAG | What is the escalation procedure when a recall affects more than 1,000 units? | RAG | 0.95 | 14.5 | — | 5 | [`019e5a7c…`](http://localhost:3000/trace/019e5a7c-09dc-7ef1-b5de-92f5f8f22b34) |
| 9 | RAG | Under what conditions can emergency procurement bypass the 3-quote rule? | RAG | 0.95 | 15.3 | — | 5 | [`019e5a7c…`](http://localhost:3000/trace/019e5a7c-4292-72b2-a0e5-ab89cf52a07a) |
| 10 | RAG | How should PHI data be handled when sharing reports with external auditors? | RAG | 0.95 | 18.7 | — | 5 | [`019e5a7c…`](http://localhost:3000/trace/019e5a7c-7e3f-7d41-a7aa-f93977890c77) |
| 11 | HYBRID | List suppliers whose defect rate exceeds the policy threshold and explain what action our policy requires. | HYBRID | 0.95 | 33.3 | 12 | 5 | [`019e5a7c…`](http://localhost:3000/trace/019e5a7c-c740-75c1-bfc4-e183496940e9) |
| 12 | HYBRID | We're low on N95 masks in US-West. What's current inventory, who can supply, and what's the emergency process? | HYBRID | 0.95 | 32.1 | 0 | 5 | [`019e5a7d…`](http://localhost:3000/trace/019e5a7d-4940-7e81-8034-8c065aa27711) |
| 13 | HYBRID | Tier-3 supplier BioEquip has the lowest prices but their contract expires next month. Should we renew based on data and policy? | HYBRID | 0.95 | 27.4 | 0 | 5 | [`019e5a7d…`](http://localhost:3000/trace/019e5a7d-c679-74e3-abd2-464ebdea8567) |

## Per-category latency summary

- **SQL** (n=5): avg 13.0s  ·  p50 11.0s  ·  p95 13.5s
- **RAG** (n=5): avg 18.0s  ·  p50 17.4s  ·  p95 18.7s
- **HYBRID** (n=3): avg 30.9s  ·  p50 32.1s  ·  p95 32.1s

## Detailed responses

### 1. [SQL] What is the total spend per warehouse region in Q1 2026?

_Intent: **SQL** · Latency: **19.7s**_

Trace: http://localhost:3000/trace/019e5a7a-6af7-7d42-b3da-69facb189694

**Response:**

In Q1 2026, total spend per warehouse region was highest in US-East ($1,064,540) and US-Central ($1,042,225), followed by EU-West ($753,183) and US-West ($714,908).

---

### 2. [SQL] List all suppliers with more than 3 cancelled orders.

_Intent: **SQL** · Latency: **10.3s**_

Trace: http://localhost:3000/trace/019e5a7a-b7d1-7002-9877-f017fdb60108

**Response:**

There are 8 suppliers with more than 3 cancelled orders, including EmergencyMed Direct, AsiaHealth Supplies, and MedTech Global.

---

### 3. [SQL] Which products have fewer than 10 days of supply in US-East?

_Intent: **SQL** · Latency: **13.5s**_

Trace: http://localhost:3000/trace/019e5a7a-dfe4-7550-851f-c265909ef31c

**Response:**

Only one product, Saline Solution IV (1L), has fewer than 10 days of supply in US-East, with 7.3 days remaining.

---

### 4. [SQL] Compare average lead time for Tier-1 vs Tier-2 suppliers.

_Intent: **SQL** · Latency: **10.5s**_

Trace: http://localhost:3000/trace/019e5a7b-149b-7d43-adec-39b1e1083c7d

**Response:**

Tier-1 suppliers have a significantly shorter average lead time of 7.9 days compared to Tier-2 suppliers, whose average lead time is approximately 15.67 days.

---

### 5. [SQL] Show month-over-month order volume for the Pharma category.

_Intent: **SQL** · Latency: **11.0s**_

Trace: http://localhost:3000/trace/019e5a7b-3d8e-7ae2-a5c5-39b48dd507db

**Response:**

Order volume for the Pharma category fluctuated between 6 and 23 orders per month from July 2025 to April 2026, with the highest volume recorded in August 2025 (23 orders) and the lowest in March 2026 (6 orders).

---

### 6. [RAG] What certifications are required to onboard a new Tier-1 supplier?

_Intent: **RAG** · Latency: **23.9s**_

Trace: http://localhost:3000/trace/019e5a7b-6882-7842-9923-6d0a748abf5f

**Response:**

To onboard a new Tier-1 supplier, several certifications must be submitted for approval [Supplier Onboarding Policy, 4. Required Documents for Onboarding]. A Tier-1 supplier is defined as one that holds an active FDA registration and maintains ISO 13485 certification [Supplier Onboarding Policy, 3. Compliance Tier Definitions]. The specific certifications required for onboarding are:

*   An active FDA registration certificate [Supplier Onboarding Policy, 4. Required Documents for Onboarding].
*   ISO 13485 certification [Supplier Onboarding Policy, 3. Compliance Tier Definitions].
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

_Intent: **RAG** · Latency: **17.4s**_

Trace: http://localhost:3000/trace/019e5a7b-c600-7be3-8f43-94cf880dda45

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

_Intent: **RAG** · Latency: **14.5s**_

Trace: http://localhost:3000/trace/019e5a7c-09dc-7ef1-b5de-92f5f8f22b34

**Response:**

For recalls affecting more than 1,000 units, the following escalation procedures are required:
*   A dedicated recall coordinator is assigned [Defective Product Recall Procedure, 4. Quarantine Process].
*   Daily status reports must be sent to the VP of Quality [Defective Product Recall Procedure, 4. Quarantine Process].
*   Customer communication is escalated to include phone calls in addition to email [Defective Product Recall Procedure, 4. Quarantine Process].
*   The Communications team prepares a press/media statement to be held on standby [Defective Product Recall Procedure, 4. Quarantine Process].

**Citations:**
- Defective Product Recall Procedure — 4. Quarantine Process
- Defective Product Recall Procedure — 3. Identification & Escalation
- Defective Product Recall Procedure — 1. Purpose
- Defective Product Recall Procedure — Preamble
- Defective Product Recall Procedure — 5. Root Cause Analysis

---

### 9. [RAG] Under what conditions can emergency procurement bypass the 3-quote rule?

_Intent: **RAG** · Latency: **15.3s**_

Trace: http://localhost:3000/trace/019e5a7c-4292-72b2-a0e5-ab89cf52a07a

**Response:**

During an active emergency, the standard 3-quote requirement for orders over $10,000 can be bypassed [Emergency Procurement Standard Operating Procedure, 3. Bypassed Controls]. Single-source procurement is permitted, but it is subject to specific conditions [Emergency Procurement Standard Operating Procedure, 3. Bypassed Controls]. A post-facto justification must be documented within 72 hours, and a justification memo is required for the bypassed control [Emergency Procurement Standard Operating Procedure, 3. Bypassed Controls], [Emergency Procurement Standard Operating Procedure, 5. Documentation Requirements]. Additionally, these single-source purchases are capped at $250,000 per supplier for each emergency event [Emergency Procurement Standard Operating Procedure, 3. Bypassed Controls].

**Citations:**
- Emergency Procurement Standard Operating Procedure — 3. Bypassed Controls
- Emergency Procurement Standard Operating Procedure — 1. Purpose
- Supplier Onboarding Policy — 6. Exceptions
- Emergency Procurement Standard Operating Procedure — 5. Documentation Requirements
- Emergency Procurement Standard Operating Procedure — 6. Emergency Supplier List

---

### 10. [RAG] How should PHI data be handled when sharing reports with external auditors?

_Intent: **RAG** · Latency: **18.7s**_

Trace: http://localhost:3000/trace/019e5a7c-7e3f-7d41-a7aa-f93977890c77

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

_Intent: **HYBRID** · Latency: **33.3s**_

Trace: http://localhost:3000/trace/019e5a7c-c740-75c1-bfc4-e183496940e9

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

_Intent: **HYBRID** · Latency: **32.1s**_

Trace: http://localhost:3000/trace/019e5a7d-4940-7e81-8034-8c065aa27711

**Response:**

We have no N95 masks in US-West, which constitutes a Level 1 Critical Supply Disruption [Emergency Procurement Standard Operating Procedure, 2. Emergency Definitions]. N95 masks are classified as critical products [Inventory Reorder Policy, 3. Safety Stock Formulas], and a Level 1 disruption is triggered when there are fewer than 3 days of supply on hand.

To address this, a Regional Warehouse Manager can declare a Regional Disruption with Procurement Manager approval [Emergency Procurement Standard Operating Procedure, 2. Emergency Definitions].

**Contradictions flagged:**

- The current inventory of 0 units in US-West is below the 3-day supply threshold required to avoid a Level 1 Critical Supply Disruption.

**Recommended actions:**

- Contact the Regional Warehouse Manager and Procurement Manager to declare a Level 1 Critical Supply Disruption for N95 masks in US-West.

- Consult the Emergency Supplier List to identify and contact suppliers for immediate procurement of N95 masks.

**Citations:**
- Inventory Reorder Policy — 3. Safety Stock Formulas
- Supplier Onboarding Policy — 2. Scope
- Emergency Procurement Standard Operating Procedure — 6. Emergency Supplier List
- Emergency Procurement Standard Operating Procedure — Preamble
- Emergency Procurement Standard Operating Procedure — 2. Emergency Definitions

---

### 13. [HYBRID] Tier-3 supplier BioEquip has the lowest prices but their contract expires next month. Should we renew based on data and policy?

_Intent: **HYBRID** · Latency: **27.4s**_

Trace: http://localhost:3000/trace/019e5a7d-c679-74e3-abd2-464ebdea8567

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
