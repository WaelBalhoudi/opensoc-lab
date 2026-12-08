# Troubleshooting Log

Real problems hit while building this lab, in roughly the order they came up,
with the actual fix. Kept here because the debugging is as instructive as the
final working state — a SOC lab that "just worked" would teach less than one
documented honestly.

## pfSense silently dropping all WAN traffic from Kali

**Symptom:** every connection from Kali to the LAN timed out, even with a
correct-looking pass rule on the WAN interface.

**Cause:** pfSense blocks "private networks" and "bogons" on the WAN
interface by default. This lab's WAN happens to be a private IP range
(`192.168.14.0/24`), so pfSense was dropping Kali's packets before they ever
reached the configured firewall rules.

**Fix:** disabled both options under the WAN interface's advanced settings.

## Linux endpoint unreachable despite a correct firewall rule

**Symptom:** `ping` and SSH from Kali to the Linux endpoint timed out; the
pfSense rule allowing that traffic was in place and (per the hit counters)
being evaluated.

**Cause:** the endpoint's `netplan` config had a static address on the LAN
interface but no default route. It could reply to traffic from `10.10.10.0/24`
but had no way to route a reply back to Kali's network.

**Fix:** added an explicit default route via the LAN gateway. Full detail in
[`docs/network-design.md`](network-design.md#routing-issue-missing-default-route-on-the-linux-endpoint).

## Suricata needs 2 GiB of RAM, not 512 MiB

**Symptom:** installing the Suricata package on pfSense (449 MiB of RAM
allocated) was a real risk of destabilizing the firewall.

**Cause:** the ET Open ruleset alone compiles to tens of megabytes of
signatures held in memory, on top of Suricata's own packet buffers and flow
tables.

**Fix:** bumped the pfSense VM to 2 GiB before installing anything. Checked
with `Status → Dashboard` before and after.

## Generic catch-all Suricata rule (the DoS detection gap)

**Symptom:** a flood against the IIS server generated hundreds of Suricata
log entries, but Wazuh's dashboard showed nothing distinguishing them from
ordinary background noise — everything landed under the same rule, same
severity.

**Cause:** Wazuh's stock Suricata integration (`rule id="86601"`) is a literal
catch-all:

```xml
<rule id="86601" level="3">
  <if_sid>86600</if_sid>
  <field name="event_type">^alert$</field>
  <description>Suricata: Alert - $(alert.signature)</description>
</rule>
```

It fires for *any* Suricata alert, regardless of what the signature actually
says — a genuine flood and a one-off protocol quirk ("SURICATA Applayer
Detect protocol only one direction") produce the exact same rule ID.

**Fix:** two custom rules layered on top of `86601` — one to filter by
signature content, one to apply a frequency threshold. Full writeup in
[`docs/detection-matrix.md`](detection-matrix.md#scenario-b--application-layer-dos-syn-flood),
rule source in
[`configs/wazuh/local_rules.xml`](../configs/wazuh/local_rules.xml).

## Wrong field path in a custom Wazuh rule

**Symptom:** the custom DoS rule above matched nothing at all in testing,
even against a known flood event.

**Cause:** the rule referenced `data.alert.signature` — the path that field
has *after* Wazuh writes the alert to `alerts.json` for storage. At the point
the rule engine actually evaluates a match, the field is still flat:
`alert.signature`, no `data.` prefix (same pattern as `event_type` in the
stock rule above).

**Fix:** confirmed the real field name with `wazuh-logtest`, fed a raw
Suricata JSON line in directly, and read back exactly which fields existed at
match time — a much faster way to debug a custom rule than editing, waiting
for a live alert, and checking the dashboard each time.

## A missing blank line broke the whole email integration

**Symptom:** Wazuh's integrator daemon logged `Syntax error: "(" unexpected`
every time it tried to run the custom alerting script — as if it were being
interpreted as a shell script rather than Python.

**Cause:** the script's first line was blank; the `#!/usr/bin/env python3`
shebang was technically on line 2. The kernel only honors a shebang on the
literal first line, so the script fell back to the default shell interpreter,
which choked on the first parenthesis it hit in real Python syntax.

**Fix:** removed the leading blank line. Worth remembering any time a script
deployed via copy-paste starts throwing shell syntax errors on valid code.

## Permission denied writing the integration's state file

**Symptom:** `[Errno 13] Permission denied: '/var/ossec/var/custom-email-alert'`
— the brute-force and flood rules were firing correctly, but no notification
followed.

**Cause:** the script tried to create its own state directory under
`/var/ossec/var/` on first run, and the `wazuh` user doesn't have write
access to create new directories there.

**Fix:** created the directory ahead of time with the right ownership
(`chown wazuh:wazuh`) instead of relying on the script to create it.

## Email backlog flood after a brief outage

**Symptom:** after pfSense was briefly powered off (WAN connectivity lost for
a few minutes), dozens of queued notification emails all arrived at once the
moment connectivity came back — looking, at first glance, like the alerting
system was spamming or malfunctioning.

**Cause:** Postfix correctly queues mail it can't deliver and retries later;
every alert fired during the outage queued up and flushed together once the
SMTP relay (Gmail) became reachable again.

**Fix:** not really a bug — this is Postfix behaving exactly as designed.
Added a per-alert-type cooldown (5 minutes) in the integration script itself
so that a *sustained* flood of matching alerts produces one notification, not
one per match. Documented as a known dependency: the notification pipeline is
only as reliable as the lab's own outbound connectivity, which is worth
calling out explicitly in a SOC design rather than treating it as a solved
problem.

## Duplicate agent registration

**Symptom:** the Endpoints Summary page listed two agents with the same IP
(`10.10.10.20`) — one active, one stuck `disconnected`.

**Cause:** the Wazuh agent on the Linux endpoint had been registered twice at
different points while setting up the lab (e.g. after a hostname or
re-provisioning step), leaving a stale entry behind.

**Fix:** removed the stale agent with `manage_agents -r <id>` from the
manager.
