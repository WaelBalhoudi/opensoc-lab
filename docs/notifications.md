# Bonus: Real-Time Notification Pipeline

Not required by the lab handout. Added on top of the base project to close
the loop between "an alert exists in the dashboard" and "an analyst actually
knows about it without staring at the screen."

## Email alerts

A custom Wazuh integration (`configs/wazuh/custom-email-alert.py`) watches
for specific rule IDs and sends a formatted HTML email per match:

- `5763`, `5551`, `40112` → SSH brute force detected
- `100050` → DoS/flood detected (the custom rule from
  [`docs/detection-matrix.md`](detection-matrix.md))

Delivery goes through a local Postfix instance relaying via Gmail (STARTTLS,
app-password auth) rather than Wazuh's built-in mailer, mainly for easier
HTML formatting and more control over per-alert-type throttling.

**Design choices worth calling out:**

- **Per-type cooldown (5 minutes).** Without it, a sustained flood — which by
  definition keeps re-triggering its own detection rule — would produce one
  email per match instead of one per incident. State is tracked in a small
  JSON file (`custom-email-alert/state.json`, gitignored, since it's
  pure runtime state) under a file lock to stay safe against concurrent
  invocations.
- **Exact rule_id matching, not a broad rule_group filter.** Early iterations
  of this script matched on the generic Suricata rule group and got flooded
  by routine protocol noise unrelated to either attack scenario — see the
  ["generic catch-all" entry](troubleshooting.md#generic-catch-all-suricata-rule)
  in the troubleshooting log for the full story of why that rule needed
  narrowing in the first place.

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

## Desktop notification (Windows)

A native Windows toast notification fires alongside the email for
high-severity alerts, so the alert is visible even with the browser
minimized — useful during live demos of the DoS scenario, where the flood
runs for only a few seconds and a buried browser tab isn't going to get
noticed in time.

![Desktop notification firing during the flood test](../screenshots/16-desktop-notification-bonus.png)

## What this deliberately doesn't cover

This pipeline has a real, documented weak point: it depends on the lab's own
outbound internet connectivity to reach the SMTP relay. See
[the email backlog entry](troubleshooting.md#email-backlog-flood-after-a-brief-outage)
in the troubleshooting log — a brief pfSense outage queues every alert fired
during that window, which then arrive all at once on reconnect. In a
production SOC this would be a single point of failure worth addressing
(e.g. a local relay with a longer retry queue, or a secondary notification
channel that doesn't share the same network path as the lab itself).
