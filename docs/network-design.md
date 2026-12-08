# Network Design

This document describes the network actually built for the lab, how it differs
from the original reference plan, and the two routing issues that came up
while standing it up.

## Topology

Two physical hosts run the six VMs:

- **Host 1** — Kali Linux, pfSense, the Windows endpoint (IIS)
- **Host 2** — the Wazuh SIEM (also running the custom alerting scripts), the
  Linux endpoint

pfSense sits between the two: its WAN side faces Kali (the "attacker"
segment), its LAN side faces the SIEM and the two monitored endpoints. This
mirrors the reference architecture's intent — segment the attacker from the
internal network — even though the addressing differs from the handout.

See [`assets/architecture.svg`](../assets/architecture.svg) for the diagram.

## Addressing

| Machine | Role | Zone | IP |
|---|---|---|---|
| Kali Linux | Attacker | WAN | `192.168.14.130` |
| pfSense | Firewall / router | WAN / LAN | `192.168.14.133` (WAN, DHCP) · `10.10.10.1` (LAN) |
| Wazuh SIEM (`wael`) | Manager, indexer, dashboard | LAN | `10.10.10.10` |
| Linux endpoint (`server`) | SSH target | LAN | `10.10.10.20` |
| Windows endpoint | IIS web server | LAN | `10.10.10.30` |

**Deviation from the reference plan:** the WAN side is DHCP-assigned
(`192.168.14.0/24`) rather than the static `192.168.56.1` in the handout,
because the WAN network is a shared virtual switch rather than a dedicated
host-only network. This doesn't change the segmentation logic — pfSense still
fully separates the attacker segment from the LAN — it just means the WAN
subnet isn't the one named in the reference table.

## Firewall rules

On the pfSense WAN interface:

- Allow TCP/22 from Kali → Linux endpoint (SSH, target of the brute-force test)
- Allow TCP/80 and TCP/443 from Kali → Windows endpoint (IIS, target of the
  flood test)
- Allow ICMP from Kali for connectivity testing
- Default deny on everything else inbound

The WAN interface also had **block private networks / bogons** disabled,
since the lab's WAN happens to sit in a private range — pfSense blocks that by
default, and it would otherwise silently drop all of Kali's traffic before it
ever reaches a firewall rule.

![pfSense WAN rules](../screenshots/01-pfsense-wan-rules.png)

**Verifying allow vs. deny from Kali:** port 80 (allowed) responds; port 3389
(never opened) times out.

![Allowed vs blocked ports](../screenshots/02-pfsense-allowed-vs-blocked.png)

## Suricata sensor placement

The reference architecture puts Suricata on the SIEM VM, listening on a
mirrored LAN interface. In this build, **Suricata runs directly on pfSense's
LAN interface (`em1`)** instead. Two reasons drove that change:

1. The SIEM and the Linux endpoint live on a different physical host than
   Kali and pfSense. A sensor on the SIEM VM only sees traffic that happens
   to reach that one NIC — it has no visibility into traffic pfSense routes
   to the Windows endpoint on the other host.
2. Placing the sensor on pfSense's LAN interface means it sees everything
   that crosses the firewall boundary, regardless of which physical host the
   destination VM lives on — which is the actual intent of the "mirror the
   LAN switch" instruction in the handout, adapted to a topology that spans
   two hosts rather than one.

This required bumping the pfSense VM's RAM from 449 MiB to 2 GiB (Suricata
with the full ET Open ruleset needs considerably more headroom than a bare
pfSense install), and disabling Hardware Checksum Offloading / TCP
Segmentation Offloading / Large Receive Offloading on the interface — Suricata
explicitly requires these off to see traffic correctly on a virtual NIC.

## Routing issue: missing default route on the Linux endpoint

At one point the Linux endpoint became unreachable from Kali (ping and SSH
both timed out), despite the pfSense rule being correct. The cause: the
endpoint's `netplan` configuration had an address on the LAN interface but no
default route, so it could reply within `10.10.10.0/24` but had nowhere to
send a reply back to Kali's network.

```yaml
ens37:
  dhcp4: no
  addresses:
    - 10.10.10.20/24
  routes:
    - to: default
      via: 10.10.10.1
```

Once the route was added and `netplan apply` run, the endpoint was reachable
again:

![SSH port reachable from Kali](../screenshots/03-ssh-port-reachable.png)

## Time synchronization

All three machines (Linux endpoint, SIEM, Windows endpoint) were checked and
synchronized via NTP (`timedatectl` on Linux, `w32tm` on Windows), aligned on
the `Africa/Tunis` (UTC+1) timezone. This matters for correlating events
across hosts in the dashboard — see
[`docs/detection-matrix.md`](detection-matrix.md) for why this was double
checked.

![NTP sync across the three machines](../screenshots/09-ntp-time-sync.png)
