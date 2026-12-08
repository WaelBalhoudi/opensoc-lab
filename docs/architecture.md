# Architecture

High-level component responsibilities. For the actual addressing, firewall
rules, and the Suricata sensor-placement decision (which differs from the
diagram below in one deliberate way), see
[`network-design.md`](network-design.md).

<p align="center">
  <img src="../assets/architecture.svg" alt="OpenSOC Lab network architecture" width="100%">
</p>

| Component | Responsibility |
|---|---|
| pfSense | Network segmentation, traffic filtering, firewall rules and logging |
| Suricata | Network traffic inspection, signature-based intrusion detection — runs on pfSense's LAN interface, not on the SIEM host (see below) |
| Wazuh | Centralized event collection, rule-based alerting, dashboards |
| Linux endpoint | SSH authentication target |
| Windows endpoint | IIS web server target, Windows Security event monitoring |
| Kali Linux | Controlled attack-traffic generation |

## One deliberate deviation from the original design

The initial plan (and the diagram above) places Suricata on the same host as
Wazuh. The lab actually spans **two physical machines**, and a sensor on the
SIEM host would only see traffic that happens to cross that one NIC — it
would have no visibility into traffic pfSense routes to a VM on the other
physical host.

Suricata was instead deployed directly on **pfSense's LAN interface**, which
sees every packet crossing the firewall boundary regardless of which
physical host the destination VM lives on. Full rationale in
[`network-design.md`](network-design.md#suricata-sensor-placement).
