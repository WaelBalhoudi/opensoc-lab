# Detection Matrix

Results of the two attack simulations, what actually detected each one, and
in what form. "Classified alert" means a rule fired and produced a named,
leveled alert — not just a raw log line passed through.

| Scenario | Source | Target | Detected by | Form | Rule ID(s) | Severity |
|---|---|---|---|---|---|---|
| SSH brute force | Kali / Hydra | Linux endpoint (`10.10.10.20:22`) | Wazuh agent on the target, reading `/var/log/auth.log` | Classified alert | `5760` (raw failure) → `5551`, `5763` (brute force) → `40112` (failures followed by success) | up to **12** |
| SYN flood | Kali / hping3 | Windows endpoint (`10.10.10.30:80`) | Suricata on pfSense's LAN interface | Raw events initially, **classified alert after a custom rule was added** | `86601` (generic, before) → `100049` + `100050` (custom, after) | **12** (custom rule) |

## Scenario A — SSH brute force

```
hydra -l labtest -P passwords.txt ssh://10.10.10.20
```

Wazuh's stock SSH ruleset handled this without any customization:

- `5760` — each individual failed login
- `5551` / `5763` — frequency-based rules firing once several failures land
  from the same source in a short window (Wazuh's built-in "ready-made" brute
  force detection, which the lab handout specifically asks you to check for)
- `40112` — "multiple authentication failures followed by a success", which
  is the single most useful alert here: it's the one that actually captures
  the shape of a successful brute force, not just noise

![Brute-force alert cascade](../screenshots/12-ssh-bruteforce-alert-cascade.png)

## Scenario B — Application-layer DoS (SYN flood)

```
sudo timeout 10 hping3 --flood -S -p 80 10.10.10.30
```

This one did **not** produce a useful alert out of the box, and that gap —
and how it was closed — is the most interesting part of this project. See
[`docs/troubleshooting.md`](troubleshooting.md#generic-catch-all-suricata-rule)
for the full story; short version:

- Suricata correctly saw the flood and logged hundreds of
  `SURICATA STREAM 3way handshake SYNACK with wrong ack` events per second —
  but Wazuh's stock integration maps *every* Suricata alert, regardless of
  content, onto a single generic rule (`86601`, level 3). A flood and a
  routine protocol quirk looked identical to the SIEM.
- Two custom Wazuh rules were added to fix this (see
  [`configs/wazuh/local_rules.xml`](../configs/wazuh/local_rules.xml)):
  - `100049` filters Suricata alerts whose signature text suggests a flood or
    a handshake anomaly
  - `100050` only fires once `100049` matches **20+ times within 30
    seconds** — turning background network noise into a non-event while
    still catching a real flood (hundreds of matches per second) reliably

![Raw Suricata alerts during the flood](../screenshots/14-flood-raw-suricata-alerts.png)

Once the threshold rule was in place, a 10-second flood from Kali produced
exactly one classified alert, which in turn triggered a desktop notification
(see [the bonus notification pipeline](../docs/notifications.md)):

![Custom rule firing — desktop notification](../screenshots/16-desktop-notification-bonus.png)

## Why the two attacks leave different traces

A brute force is an application-layer event — every failed login is a
legitimate authentication attempt as far as TCP/IP is concerned, and it's the
target host's own authentication stack (PAM/sshd) that's the natural,
first-hand witness. A SYN flood isn't an authentication problem at all: each
individual SYN packet is perfectly valid, and what makes it an attack is
volume and timing observed across the network, not the content of any single
packet. That's exactly the kind of pattern a host-level log can't see and a
network-level IDS is built for — which is also why the flood needed a
purpose-built correlation rule instead of relying on an off-the-shelf
authentication rule the way the brute force did.
