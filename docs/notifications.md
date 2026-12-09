# Bonus: Real-Time Notification Pipelines

Not required by the lab handout. Added on top of the base project to close
the loop between "an alert exists in the dashboard" and "an analyst actually
knows about it without staring at the screen."

There are **two independent pipelines**, triggered by the same Wazuh rules
but delivering through completely different mechanisms — deliberately, so
that one failing (see the Postfix outage story below) doesn't take the other
down with it.

| | Email | Desktop |
|---|---|---|
| Trigger | Rules `5763`/`5551`/`40112` (brute force), `100050` (DoS) | Any rule at severity level ≥ 10 |
| Delivery | Wazuh integration → Python script → local Postfix → Gmail | Wazuh integration → Python API → SQLite → Windows polling agent → BurntToast |
| State tracking | Per-rule-type cooldown (`state.json`) | Last-processed alert ID (`last-id.txt`) |
| Runs on | The Wazuh manager only | Wazuh manager (API) + Windows endpoint (agent) |

---

## Pipeline 1 — Email

A custom Wazuh integration (`configs/wazuh/custom-email-alert.py`) watches
for specific rule IDs and sends a formatted HTML email per match.

```
Rule ID 5763/5551/40112/100050 fires
          │
          ▼
wazuh-integratord invokes custom-email-alert
          │
          ▼
cooldown check (state.json) ──► suppressed if < 5 min since last of same type
          │ (not suppressed)
          ▼
HTML email composed and handed to local Postfix
          │
          ▼
Postfix relays via smtp.gmail.com:587 (STARTTLS)
```

![SSH brute-force alert email](../screenshots/19-email-alert-ssh-bruteforce.png)
![DoS/flood alert email](../screenshots/20-email-alert-dos-flood.png)

**Design choices worth calling out:**

- **Per-type cooldown (5 minutes).** Without it, a sustained flood — which by
  definition keeps re-triggering its own detection rule — would produce one
  email per match instead of one per incident. State lives in a small JSON
  file (`custom-email-alert/state.json`, gitignored as pure runtime state)
  guarded by a file lock against concurrent invocations.
- **Exact rule_id matching, not a broad rule_group filter.** Early iterations
  matched on the generic Suricata rule group and got flooded by routine
  protocol noise unrelated to either attack scenario — see the
  ["generic catch-all" entry](troubleshooting.md#generic-catch-all-suricata-rule)
  in the troubleshooting log.
- Delivery goes through a local Postfix relay rather than Wazuh's built-in
  mailer, mainly for HTML formatting control and the cooldown logic above.

## Pipeline 2 — Windows Desktop Notification

Completely separate stack: **Wazuh → a Python notification API → SQLite →
a PowerShell polling agent on the Windows endpoint → BurntToast**. Wazuh
never talks to Windows directly — it hands the alert to the API, and the
Windows agent is the one that comes and gets it.

```
Rule fires at severity ≥ 10
          │
          ▼
Wazuh integration "custom-opensoc-notify" → HTTP POST
          │        (alert id, rule id, description, severity,
          │         source/dest IP, timestamp, agent info)
          ▼
Python API  ·  10.10.10.10:8765  ·  /opt/opensoc-notify
          │
          ▼
SQLite  (alert queue — keeps alerts until the Windows agent collects them)
          │
          ▲  HTTP GET + token, polled on a schedule
          │
PowerShell agent  ·  Windows endpoint  ·  %LOCALAPPDATA%\OpenSOC\
          │
          ├─ compares the newest alert ID against last-id.txt
          ├─ skips anything already seen (de-duplication)
          └─ new alert → BurntToast
                              │
                              ▼
                 Native Windows desktop notification
```

![Desktop notification firing during the flood test](../screenshots/16-desktop-notification-bonus.png)

### Components

| Piece | Where | Purpose |
|---|---|---|
| `custom-opensoc-notify` | Wazuh manager integration | Posts qualifying alerts (level ≥ 10) to the API |
| Notification API | `10.10.10.10:8765`, `/opt/opensoc-notify`, run as a `systemd` service (`opensoc-notify`) | Receives, stores, and serves alerts |
| SQLite database | Same host as the API | Holds alerts until the Windows agent retrieves them |
| `opensoc-agent.ps1` | `%LOCALAPPDATA%\OpenSOC\` on the Windows endpoint | Polls the API, de-duplicates, triggers BurntToast |
| `token.dpapi` | Same folder | API auth token, encrypted at rest with Windows DPAPI (per-user, non-exportable) |
| `last-id.txt` | Same folder | Last alert ID the agent has already shown — the de-duplication mechanism |
| `agent.log` | Same folder | Agent activity log for troubleshooting |
| BurntToast 1.1.0 | PowerShell module | Renders the native Windows toast |
| Task Scheduler task `OpenSOC Notification Agent` | Windows endpoint | Runs the agent automatically, hidden, in the user's session (required — a toast notification needs an interactive session, which is why this isn't a Windows *service* running as SYSTEM) |

### Useful commands

```bash
# Linux side (Wazuh manager)
sudo systemctl status opensoc-notify
curl http://10.10.10.10:8765/health
sudo ss -lntp | grep 8765
```

```powershell
# Windows side
Get-Module BurntToast -ListAvailable
Get-ScheduledTask -TaskName "OpenSOC Notification Agent"
Get-ScheduledTaskInfo -TaskName "OpenSOC Notification Agent"
Get-Content "$env:LOCALAPPDATA\OpenSOC\agent.log" -Tail 20
Get-Content "$env:LOCALAPPDATA\OpenSOC\last-id.txt"
```

### Design rationale

Questions this design should be able to answer on its own, without needing
to memorize the commands above:

| Question | Answer |
|---|---|
| Why a Python API in the middle, instead of Wazuh calling Windows directly? | Wazuh runs on Linux and has no native way to raise a Windows toast; the API is a small, host-agnostic hand-off point between the two. It also means the notification path doesn't depend on Windows being reachable from the Wazuh manager at all — the agent reaches out, not the other way around. |
| Why SQLite instead of just holding the latest alert in memory? | The Windows agent polls on its own schedule, not instantly — a queue means no alert is lost between polls, and multiple alerts that land close together are all still delivered, not overwritten. |
| Why port 8765? | Arbitrary, unprivileged, and not used by anything else in the lab — the specific number carries no meaning beyond that. |
| Why a token, and why DPAPI for it? | The API has no reason to be open to anything but this one agent; a plaintext token file would defeat the point, so it's encrypted with DPAPI, which ties it to the Windows user account that created it and makes the file useless if copied elsewhere. |
| Why poll instead of push (e.g. a webhook into Windows)? | Simpler and more robust on a lab network: no inbound port needs to be open on the Windows endpoint, and a missed poll just means the next poll picks it up. |
| How are duplicate notifications avoided? | `last-id.txt` tracks the highest alert ID already shown; each poll only acts on IDs higher than that. |
| Why Task Scheduler instead of a Windows service? | A BurntToast notification needs to render in an interactive desktop session. A service running as `SYSTEM` has no desktop to render into; a scheduled task running in the logged-in user's session does. |

### What this deliberately doesn't cover

Both pipelines share one honest limitation worth stating rather than hiding:
the email path depends on the lab's own outbound internet connectivity to
reach the SMTP relay, and the desktop path depends on the Windows agent
actually being logged in and polling. See
[the email backlog entry](troubleshooting.md#email-backlog-flood-after-a-brief-outage)
in the troubleshooting log for what happened the one time that assumption
didn't hold — a brief pfSense outage queued every alert fired during that
window, which then all arrived at once on reconnect. In a production SOC,
either of these single points of failure would be worth addressing (a local
mail relay with a longer retry queue; a notification channel that doesn't
share a network path with the thing it's monitoring).
