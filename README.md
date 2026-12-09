# OpenSOC Lab — Network Defense & Threat Detection

<p align="center">
  <img src="assets/banner.png" alt="OpenSOC Lab — Network Defense & Threat Detection" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/pfSense-Firewall-212121?logo=pfsense&logoColor=white" alt="pfSense">
  <img src="https://img.shields.io/badge/Suricata-Network_IDS-EF3B2D" alt="Suricata">
  <img src="https://img.shields.io/badge/Wazuh-SIEM_%26_XDR-005571?logo=wazuh&logoColor=white" alt="Wazuh">
  <img src="https://img.shields.io/badge/Kali_Linux-Authorized_Testing-557C94?logo=kalilinux&logoColor=white" alt="Kali Linux">
  <img src="https://img.shields.io/badge/Linux-Monitored_Endpoint-FCC624?logo=linux&logoColor=black" alt="Linux">
  <img src="https://img.shields.io/badge/Windows-Monitored_Endpoint-0078D4?logo=windows&logoColor=white" alt="Windows">
  <img src="https://img.shields.io/badge/VMware_Workstation-Virtual_Lab-607078?logo=vmware&logoColor=white" alt="VMware">
  <img src="https://img.shields.io/badge/Status-Completed-22C55E" alt="Completed">
</p>

**Build. Monitor. Detect. Investigate.**

OpenSOC Lab is a hands-on cybersecurity project focused on network defense, firewall administration, intrusion detection, centralized security monitoring, and incident investigation in an isolated virtual environment.

The project integrates **pfSense**, **Suricata IDS**, and **Wazuh SIEM** to investigate suspicious network activity, collect Linux and Windows security events, validate detection capabilities, and document remediation strategies.

Developed as part of a Firewalls & Intrusion Detection Systems (IDS) project, OpenSOC Lab also serves as a practical cybersecurity portfolio demonstrating infrastructure configuration, security monitoring, detection validation, troubleshooting, and technical documentation.

> **Project status:** Complete. Both attack scenarios were run end to end, detected, documented, and are reproducible from the configs in this repo. A handful of problems came up along the way — see [Lessons Learned](#lessons-learned) and [`docs/troubleshooting.md`](docs/troubleshooting.md) for the real debugging story rather than a sanitized summary.

---

## Table of Contents

- [Objectives](#objectives)
- [Project Scope](#project-scope)
- [Architecture](#architecture)
- [Network Plan](#network-plan)
- [Technology Stack](#technology-stack)
- [Security Monitoring Workflow](#security-monitoring-workflow)
- [Security Tests Performed](#security-tests-performed)
- [Detection Matrix](#detection-matrix)
- [SIEM Dashboard](#siem-dashboard)
- [Incident Investigation](#incident-investigation)
- [Bonus: Real-Time Notifications](#bonus-real-time-notifications)
- [Repository Structure](#repository-structure)
- [Implementation Roadmap](#implementation-roadmap)
- [Deliverables](#deliverables)
- [Lab Constraints](#lab-constraints)
- [Lessons Learned](#lessons-learned)
- [Disclaimer](#disclaimer)

---

## Objectives

The main objectives of OpenSOC Lab are to:

- Configure firewall policies and network segmentation using pfSense.
- Deploy Suricata as a Network Intrusion Detection System (NIDS).
- Deploy Wazuh for centralized security event collection, analysis, and alerting.
- Integrate Suricata events into the SIEM.
- Collect and investigate Linux and Windows endpoint logs.
- Monitor SSH authentication attempts and web server activity.
- Conduct controlled security tests in an isolated laboratory.
- Validate detections using logs, alerts, timestamps, and supporting evidence.
- Investigate incidents and document appropriate remediation measures.
- Develop technical documentation suitable for academic assessment and a professional portfolio.

## Project Scope

The project follows five technical parts based on the SOC mini-project assignment, followed by a portfolio documentation phase.

| Part | Scope |
|---|---|
| 1 | Network topology, segmentation, and pfSense firewall configuration |
| 2 | Wazuh SIEM and Suricata IDS deployment and integration |
| 3 | Linux and Windows endpoint log collection |
| 4 | Controlled SSH brute-force and web traffic flood testing |
| 5 | SIEM dashboard development and incident reporting |
| 6 | Portfolio documentation, final validation, and presentation |

The primary SIEM implementation is **Wazuh**. ELK is an alternative mentioned in the assignment, but this repository documents the Wazuh implementation.

The laboratory focuses on defensive security and detection validation rather than offensive tool development.

---

## Architecture

<p align="center">
  <img src="assets/architecture.svg" alt="OpenSOC Lab network architecture: Kali, pfSense, LAN switch with SPAN, Wazuh SIEM with Suricata, Linux and Windows endpoints" width="100%">
</p>

**As actually built, Suricata runs on pfSense's LAN interface, not on the Wazuh host shown in the diagram above.** The lab spans two physical machines; a sensor on the SIEM VM alone would never see traffic pfSense routes to a VM on the other host. Putting the sensor on pfSense's LAN interface instead means it sees everything crossing the firewall boundary regardless of which physical host the destination lives on. Full rationale in [`docs/architecture.md`](docs/architecture.md) and [`docs/network-design.md`](docs/network-design.md#suricata-sensor-placement).

### Component responsibilities

| Component | Responsibility |
|---|---|
| pfSense | Network segmentation, traffic filtering, firewall rules, and firewall logging |
| Suricata | Network traffic inspection and signature-based intrusion detection |
| Wazuh | Centralized event collection, analysis, alerting, and visualization |
| Linux endpoint | SSH authentication monitoring |
| Windows endpoint | Windows Security event monitoring and IIS access-log integration |
| Kali Linux | Controlled security test traffic generation |
| SIEM dashboard | Security event analysis, detection validation, and investigation |

---

## Network Plan

The addressing below is what the lab actually runs on — it differs from the reference plan in the assignment on one point (the WAN subnet), noted below.

| Machine | Role | Zone | IP address |
|---|---|---|---|
| pfSense | Firewall and router | WAN / LAN | `192.168.14.133` (WAN) / `10.10.10.1` (LAN) |
| Kali Linux | Authorized test machine | WAN | `192.168.14.130` |
| Wazuh SIEM | SIEM + Suricata sensor host | LAN | `10.10.10.10` |
| Linux endpoint | SSH target | LAN | `10.10.10.20` |
| Windows endpoint | IIS web server, monitored endpoint | LAN | `10.10.10.30` |

**Addressing note:** the WAN side is DHCP-assigned (`192.168.14.0/24`) rather than the assignment's reference `192.168.56.1`, because the WAN network here is a shared virtual switch rather than a dedicated host-only network. The segmentation logic is unaffected — pfSense still fully separates the attacker segment from the LAN.

### Network design requirements — status

- [x] Separate the test network from the internal monitored LAN.
- [x] Configure pfSense interfaces and routing according to the actual virtual topology.
- [x] Apply a restrictive firewall policy and explicitly document necessary exceptions.
- [x] Enable firewall logging for relevant allowed and blocked traffic.
- [x] Validate Suricata's visibility of the traffic used in the tests.
- [x] Keep the laboratory isolated from home, university, and public networks.
- [x] Document the actual topology and differences from the reference design.

Full writeup, including the two routing problems hit along the way, in [`docs/network-design.md`](docs/network-design.md).

---

## Technology Stack

| Technology | Purpose |
|---|---|
| pfSense | Firewall administration, traffic filtering, and network segmentation |
| Suricata | Network intrusion detection (NIDS) |
| Wazuh | SIEM, security event analysis, and alerting |
| Linux | Server authentication and system log collection |
| Windows | Endpoint security and authentication monitoring |
| Kali Linux | Controlled security testing |
| VMware Workstation | Virtualization and laboratory networking |
| Python / Postfix | Custom real-time email notification pipeline (bonus) |
| PowerShell | Native desktop alert notifications (bonus) |
| Git | Version control and project history |
| Markdown | Technical documentation and incident reports |

---

## Security Monitoring Workflow

1. Generate controlled test activity inside the isolated laboratory.
2. Apply the configured pfSense firewall rules.
3. Inspect relevant network traffic with Suricata.
4. Generate Linux, Windows, and web server logs from the monitored endpoints.
5. Collect Suricata events and endpoint logs in Wazuh.
6. Examine the resulting events and determine whether a specific detection rule generated an alert.
7. Correlate evidence across firewall logs, network IDS events, and endpoint logs.
8. Record the outcome, identify detection gaps, and recommend remediation.
9. Repeat the test to verify whether the remediation improves detection.

This is exactly what happened on the DoS scenario below: step 6 initially came back negative, which led to steps 8–9 and a custom Wazuh rule.

---

## Security Tests Performed

Both tests were run from Kali, against lab-owned VMs only, with a purpose-built test account for the SSH scenario.

### Test A — SSH Brute-Force Detection

**Result: Detected**, by Wazuh's stock SSH ruleset, no customization required.

- `hydra -l labtest -P passwords.txt ssh://10.10.10.20`
- Detected via `/var/log/auth.log` on the target, classified by rules `5551`/`5763` (brute force) and `40112` (failures followed by a success)
- Full account in [`reports/incident-ssh-bruteforce.md`](reports/incident-ssh-bruteforce.md)

### Test B — Abnormal Web Traffic / Flood Detection

**Result: Partially detected, then detected after remediation.** Suricata saw the flood from the start; Wazuh's stock integration didn't classify it usefully until a custom rule was added.

- `sudo timeout 10 hping3 --flood -S -p 80 10.10.10.30`
- Initially: hundreds of raw Suricata events under the generic rule `86601` (level 3), indistinguishable from background noise
- After remediation: a purpose-built two-stage threshold rule (`100049`/`100050`, see [`configs/wazuh/local_rules.xml`](configs/wazuh/local_rules.xml)) produces exactly one classified alert (level 12) per flood
- Full account in [`reports/incident-dos-flood.md`](reports/incident-dos-flood.md)

A single-source flood from one Kali VM is a single-source DoS, not a distributed attack — described as such throughout, not inflated into a "DDoS."

---

## Detection Matrix

| Test | Objective | Expected Detection | Observed Result | Rule ID(s) | Classification |
|---|---|---|---|---|---|
| SSH failed logins | Detect repeated authentication failures | Wazuh authentication alert | Cascade of raw events → frequency alert → success-after-failures alert | `5760` → `5551`/`5763` → `40112` | **Detected** |
| Web traffic flood | Identify abnormal web/network traffic | Suricata alert, classified by severity | Raw signature noise only, until a custom threshold rule was added | `86601` (generic) → `100049`/`100050` (custom) | **Partially detected → Detected (after remediation)** |

Full detail, evidence, and the exact rule logic: [`docs/detection-matrix.md`](docs/detection-matrix.md).

---

## SIEM Dashboard

A single Wazuh dashboard covers all four required panels, validated against both test scenarios replayed together so the two spikes are visibly distinct:

1. **Authentication failures over time** — Linux and Windows, split by agent
2. **Web traffic activity** — IIS error-rate requests over time (see the dashboard note in [`docs/detection-matrix.md`](docs/detection-matrix.md) on why this tracks errors specifically, not all traffic)
3. **Recent Suricata alerts** — chronological, with severity
4. **Alert distribution by type** — over the full test period

<p align="center">
  <img src="screenshots/17-final-dashboard.png" alt="Final Wazuh dashboard with all four panels" width="100%">
</p>

---

## Incident Investigation

Two full incident reports, each covering observation, analysis, impact, and recommendations:

- [`reports/incident-ssh-bruteforce.md`](reports/incident-ssh-bruteforce.md)
- [`reports/incident-dos-flood.md`](reports/incident-dos-flood.md)

Synthesis tying all five parts together — why neither the SIEM nor the IDS alone would have been enough, and what pfSense specifically contributes: [`docs/synthesis.md`](docs/synthesis.md).

---

## Bonus: Real-Time Notifications

Not required by the assignment. Added so a detected attack actually reaches
an analyst in real time rather than sitting in a dashboard — via **two
independent pipelines**, so one failing doesn't take the other down with it:

- **Email.** A custom Wazuh integration emails a formatted alert for the
  brute-force and custom DoS rules, with a per-type cooldown so a sustained
  attack produces one notification, not a flood of them.
- **Windows desktop notification.** A separate pipeline — Wazuh → a small
  Python API → SQLite → a PowerShell polling agent on the Windows endpoint →
  BurntToast — raises a native Windows toast for any alert at severity ≥ 10,
  without Wazuh ever talking to Windows directly.

<p align="center">
  <img src="screenshots/19-email-alert-ssh-bruteforce.png" alt="SSH brute-force email alert" width="420">
  <img src="screenshots/20-email-alert-dos-flood.png" alt="DoS/flood email alert" width="420">
</p>

Full architecture for both pipelines, the components involved, and one
honest shared limitation (both depend on the lab's own network staying up)
are written up in [`docs/notifications.md`](docs/notifications.md).

---

## Repository Structure

```text
opensoc-lab/
├── README.md
├── LICENSE
├── assets/
│   ├── banner.png
│   └── architecture.svg
├── docs/
│   ├── architecture.md
│   ├── network-design.md
│   ├── detection-matrix.md
│   ├── troubleshooting.md
│   ├── notifications.md
│   └── synthesis.md
├── configs/
│   ├── README.md
│   ├── pfsense/
│   │   └── wan-rules-summary.md
│   ├── wazuh/
│   │   ├── local_rules.xml
│   │   ├── ossec-integration-snippet.xml
│   │   └── custom-email-alert.py
│   └── windows/
│       └── ossec-iis-localfile.xml
├── reports/
│   ├── incident-ssh-bruteforce.md
│   └── incident-dos-flood.md
├── screenshots/
│   └── (20 numbered screenshots referenced throughout docs/ and reports/)
└── .gitignore
```

### Documentation

- `architecture.md` — logical architecture, component responsibilities, and the sensor-placement deviation
- `network-design.md` — actual topology, addressing, firewall rules, routing fixes
- `detection-matrix.md` — both test cases, observed results, rule logic
- `troubleshooting.md` — every real problem hit and how it was fixed
- `notifications.md` — the bonus email/desktop alerting pipeline
- `synthesis.md` — why all three layers (SIEM, IDS, firewall) were necessary

### Configuration and evidence

Configuration files and screenshots have been sanitized before publication — no credentials, real email addresses, or API keys are committed. The email integration reads its sender/recipient addresses from environment variables rather than hardcoding them; see [`configs/README.md`](configs/README.md).

---

## Implementation Roadmap

- [x] **Phase 1 — Network Topology and pfSense**
  - Documented the topology and addressing.
  - Configured the WAN/LAN interfaces and firewall rules.
  - Enabled logging and validated allowed and blocked traffic.
  - Documented the actual traffic path and the routing issue hit along the way.

- [x] **Phase 2 — Wazuh and Suricata**
  - Deployed Wazuh and validated its services.
  - Deployed Suricata in IDS mode — on pfSense's LAN interface (deviation documented).
  - Enabled `eve.json` output.
  - Configured Suricata event ingestion into Wazuh.
  - Validated sensor visibility and event ingestion.

- [x] **Phase 3 — Linux and Windows Log Integration**
  - Configured the Wazuh agents.
  - Validated Linux SSH authentication log collection.
  - Validated Windows Security event collection.
  - Integrated IIS web server logs.
  - Created the initial authentication visualization.

- [x] **Phase 4 — Controlled Security Testing**
  - Performed the SSH brute-force detection test — detected out of the box.
  - Performed the controlled flood test — not usefully detected out of the box.
  - Collected logs and inspected alert behavior.
  - Documented the detection gap and built a custom remediation rule.
  - Retested — the remediation works, one alert per flood.

- [x] **Phase 5 — Dashboard and Incident Reports**
  - Created all four required SIEM dashboard visualizations.
  - Validated the dashboard against both replayed test scenarios.
  - Produced both incident reports.
  - Completed the detection matrix and technical synthesis.

- [x] **Phase 6 — Portfolio Publication**
  - Finalized diagrams and documentation.
  - Added sanitized evidence from verified tests.
  - Documented troubleshooting and lessons learned.
  - Reviewed the README, repository structure, and licensing.
  - Published with accurate implementation-status claims.

---

## Deliverables

- [x] Annotated network architecture and IP addressing documentation.
- [x] Configured pfSense firewall rules and representative firewall logs.
- [x] Verified Suricata event generation and packet-visibility assessment.
- [x] Wazuh SIEM with validated event ingestion.
- [x] Linux and Windows endpoint log collection.
- [x] Controlled test procedures and recorded results.
- [x] A detection matrix mapping test activity to observed events and alerts.
- [x] A dashboard covering authentication activity, web traffic, and IDS alerts.
- [x] Two incident reports with evidence, analysis, impact, and recommendations.
- [x] Sanitized configuration files and reproducible setup documentation.
- [x] Screenshots of verified dashboards, alerts, and relevant configuration.
- [x] Troubleshooting notes and lessons learned.
- [x] *(Bonus, beyond the assignment)* Real-time email and desktop notifications.

---

## Lab Constraints

The laboratory runs on two Windows PCs, each with approximately 8 GB of RAM and limited disk capacity, using VMware Workstation.

The design therefore prioritizes:

- A minimal number of virtual machines and services.
- Careful allocation of memory, CPU, and disk space.
- Validation of connectivity before deploying additional components.
- Documented separation between the test network and monitored LAN.
- Practical testing within the available hardware limits.

**Cross-host networking note:** VMware host-only networks are local to their respective host machines — VMs on separate physical PCs don't automatically share one. This is precisely why Suricata ended up on pfSense's LAN interface rather than the SIEM host: it's the one place in this two-host topology that reliably sees traffic regardless of which machine a destination VM runs on. See [`docs/network-design.md`](docs/network-design.md#suricata-sensor-placement).

pfSense itself also needed more RAM than initially allocated (449 MiB → 2 GiB) once Suricata and the full ET Open ruleset were added — noted in [`docs/troubleshooting.md`](docs/troubleshooting.md#suricata-needs-2-gib-of-ram-not-512-mib).

---

## Lessons Learned

The short version — full writeups with root cause and fix for each in [`docs/troubleshooting.md`](docs/troubleshooting.md):

- pfSense blocks "private networks"/"bogons" on WAN by default — a real problem when the lab's own WAN happens to be a private range.
- A missing default route on an otherwise-correctly-firewalled host is invisible until you test from *outside* its own subnet.
- Suricata needs real memory headroom (2 GiB, not 512 MiB) once a full signature set is loaded.
- **The most important one:** a generic "any IDS alert" rule looks like detection coverage but isn't — it took a deliberate, threshold-based custom rule to actually distinguish a flood from routine network noise. This is the one finding worth remembering beyond this specific lab.
- A rule field path that's correct in stored alert JSON (`data.alert.signature`) is not the same path the rule engine sees at match time (`alert.signature`) — `wazuh-logtest` with a raw log line is the fast way to confirm this instead of guessing through the dashboard.
- A missing blank line can make a valid Python script get interpreted as a broken shell script, if the shebang isn't the literal first line.
- An email notification pipeline is only as reliable as the lab's own outbound connectivity — a brief outage doesn't lose alerts, but it does queue and flood-deliver them all at once on reconnect, which is worth designing around (or at least documenting) rather than being surprised by.

---

## Disclaimer

OpenSOC Lab is intended for educational, research, and defensive cybersecurity purposes.

All security testing must be restricted to systems owned by the project team or explicitly authorized for testing. Attack simulations must remain within the isolated laboratory environment.

The project does not authorize testing against public systems, university infrastructure, or third-party networks.

Configuration files, logs, and screenshots have been reviewed and sanitized before publication to remove credentials, tokens, personal information, and sensitive network details.

The project documents the security controls implemented and the results observed during testing. It does not claim complete protection or guaranteed detection of every attack.

---

<p align="center">
  <sub>OpenSOC Lab · Network Defense & Threat Detection · Educational Cybersecurity Project</sub>
</p>
