# Incident Report — Application-Layer DoS (SYN Flood)

| | |
|---|---|
| **Target** | Windows endpoint, `10.10.10.30`, IIS (port 80) |
| **Source** | Kali Linux, `192.168.14.130` |
| **Tool** | hping3 (`sudo timeout 10 hping3 --flood -S -p 80 10.10.10.30`) |
| **Detected by** | Suricata on pfSense's LAN interface (`em1`) |
| **Highest severity reached** | Level 12 (custom rule `100050`, added during this project) |

## Summary

A 10-second SYN flood against the IIS web server was simulated from Kali.
Unlike the brute-force scenario, this one was **not** usefully detected out
of the box — Suricata saw the flood correctly, but Wazuh's stock integration
classified every Suricata alert under one generic, low-severity rule
regardless of content. A custom two-stage Wazuh rule was developed during
this project specifically to close that gap; see
[`docs/detection-matrix.md`](../docs/detection-matrix.md) for the detection
logic and [`configs/wazuh/local_rules.xml`](../configs/wazuh/local_rules.xml)
for the rule source.

## Timeline / Observed

- Within seconds of the flood starting, Suricata logged hundreds of
  `SURICATA STREAM 3way handshake SYNACK with wrong ack` events — the
  TCP stack's handshake tracking breaking down under the volume of
  incomplete connections
- Initially, all of these landed under the generic rule `86601` (level 3),
  indistinguishable from routine background noise
- After the custom rule was deployed, the same flood produced exactly **one**
  classified alert (`100050`, level 12), once the 20-matches-in-30-seconds
  threshold was crossed — and triggered a desktop notification in real time
  (see [`docs/notifications.md`](../docs/notifications.md))

![Raw alerts during the flood](../screenshots/14-flood-raw-suricata-alerts.png)
![Custom rule firing with desktop notification](../screenshots/16-desktop-notification-bonus.png)

## Analysis

A SYN flood isn't an application-layer violation — every individual packet
is a technically valid TCP SYN. What makes it an attack is volume and timing
observed across many packets, which is only visible at the network level,
not in any single host's application log. That's precisely the role Suricata
plays here: it sits on pfSense's LAN interface and sees the flood
independently of whether the target host itself notices anything.

In this test, the target's IIS service showed no observable disruption
within the short 10-second window — the real point of the exercise was
validating that the detection chain could see the attack at all, not
measuring its impact at scale.

## Impact

Limited in this controlled test due to the short duration. A sustained flood
of this kind, at scale, would be expected to exhaust the target's connection
table and produce a genuine denial of service for legitimate clients.

## Recommendation

- **Rate limiting at pfSense.** Cap new connections per source per time
  window at the firewall, ahead of the target host.
- **SYN cookies.** Enable on the target OS to avoid committing resources to
  half-open connections.
- **Correlation rule, not raw signature matching.** The fix applied here —
  layering a frequency threshold on top of Suricata's raw signature output —
  is the general pattern worth keeping: a single anomalous packet is noise, a
  sustained rate of them is an incident.
