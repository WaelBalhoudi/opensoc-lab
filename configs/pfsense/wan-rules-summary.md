# pfSense WAN Rules

pfSense configuration isn't exported here as a config file (its backup XML
contains the full system state, including things that shouldn't be in a
public repo). This is the WAN ruleset as actually configured, in order:

| # | Protocol | Source | Destination | Port | Description |
|---|---|---|---|---|---|
| 1 | TCP | `192.168.14.130` (Kali) | `10.10.10.20` | any | SSH from Kali to the Linux endpoint |
| 2 | TCP | `192.168.14.130` (Kali) | `10.10.10.30` | 443 | HTTPS from Kali to IIS |
| 3 | TCP | `192.168.14.130` (Kali) | `10.10.10.30` | 80 | HTTP from Kali to IIS |
| 4 | ICMP | `192.168.14.130` (Kali) | any | — | Temporary — connectivity testing |
| — | any | any | any | any | Default deny (implicit) |

Also required on the WAN interface's advanced settings:

- **Block private networks**: disabled — the lab's WAN happens to sit in a
  private range, and pfSense drops this traffic by default before it ever
  reaches the rules above.
- **Block bogon networks**: disabled, same reason.

See [`screenshots/01-pfsense-wan-rules.png`](../../screenshots/01-pfsense-wan-rules.png)
for the live rule table, and
[`docs/network-design.md`](../../docs/network-design.md) for the full
addressing plan and rationale.
