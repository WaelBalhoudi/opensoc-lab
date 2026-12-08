# Configs

Real configuration used in this lab, trimmed of anything secret (credentials,
real email addresses, internal-only paths beyond what's needed to understand
the setup).

- **`wazuh/local_rules.xml`** — the two custom correlation rules
  (`100049`/`100050`) that turn Suricata's generic flood signature noise into
  one classified alert. Drop into `/var/ossec/etc/rules/local_rules.xml` on
  the manager, then `wazuh-control restart`.
- **`wazuh/ossec-integration-snippet.xml`** — the `<integration>` block
  wiring the rule IDs above to the email script. Goes into
  `/var/ossec/etc/ossec.conf`, as a sibling of `<global>` — see the comment
  in the file for why that placement matters.
- **`wazuh/custom-email-alert.py`** — the notification script itself (see
  [`../docs/notifications.md`](../docs/notifications.md) for the full design).
  Reads its sender/recipient addresses from environment variables
  (`SOC_ALERT_SENDER`, `SOC_ALERT_RECIPIENTS`) rather than hardcoding them —
  set those via a systemd drop-in or `/etc/environment` on the manager before
  deploying.
- **`windows/ossec-iis-localfile.xml`** — the `<localfile>` block that gets
  IIS access logs into Wazuh at all.
- **`pfsense/wan-rules-summary.md`** — the WAN firewall ruleset, as a table
  rather than an exported pfSense config (which would include unrelated
  system state).
