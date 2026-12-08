#!/usr/bin/env python3
"""
Custom Wazuh integration: emails a formatted HTML alert for a small set of
rule IDs (SSH brute force, custom DoS/flood threshold rule), with a per-type
cooldown so a sustained attack produces one notification, not one per match.

Deployed at /var/ossec/integrations/custom-email-alert (no extension — Wazuh
calls the extension-less file; keep this .py as the source and copy it over
after every edit):

    cp custom-email-alert.py /var/ossec/integrations/custom-email-alert
    chmod 750 /var/ossec/integrations/custom-email-alert{,.py}
    chown root:wazuh /var/ossec/integrations/custom-email-alert{,.py}

Relies on a local Postfix relay (smtp_server="localhost" in smtplib.SMTP
below) rather than talking to an external SMTP server directly — see
docs/notifications.md for why.

Configuration is read from environment variables so no address or secret
ever needs to be committed to this file:

    SOC_ALERT_SENDER      the From: address (must match the account Postfix
                          is authenticated as)
    SOC_ALERT_RECIPIENTS  comma-separated list of recipient addresses

NOTE ON THE SHEBANG LINE ABOVE: it must be the literal first line of the
deployed file, no blank line before it. See docs/troubleshooting.md for what
happens otherwise (spoiler: Wazuh tries to run it as a shell script).
"""
import sys
import json
import html
import os
import time
import fcntl
import tempfile
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

SENDER = os.environ.get("SOC_ALERT_SENDER", "soc-alerts@example.invalid")
RECIPIENTS = [
    addr.strip()
    for addr in os.environ.get("SOC_ALERT_RECIPIENTS", "").split(",")
    if addr.strip()
]

BRUTE_FORCE_RULES = {"5763", "5551", "40112"}
DOS_RULE = "100050"

COOLDOWN_SECONDS = 300  # one email per rule type per 5 minutes

STATE_DIR = "/var/ossec/var/custom-email-alert"
STATE_FILE = os.path.join(STATE_DIR, "state.json")
LOCK_FILE = os.path.join(STATE_DIR, "state.lock")


def safe(value):
    return html.escape(str(value if value is not None else "N/A"))


def save_state(state):
    # STATE_DIR must already exist with the right ownership (wazuh:wazuh) —
    # the wazuh user doesn't have permission to create new directories under
    # /var/ossec/var/ itself. See docs/troubleshooting.md.
    fd, temp_path = tempfile.mkstemp(dir=STATE_DIR)
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(state, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp_path, STATE_FILE)
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def should_send(key):
    with open(LOCK_FILE, "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            try:
                with open(STATE_FILE) as f:
                    state = json.load(f)
            except FileNotFoundError:
                state = {}

            now = time.time()
            last_sent = state.get(key, {}).get("last_sent", 0)

            if now - last_sent < COOLDOWN_SECONDS:
                return False

            state[key] = {"last_sent": now}
            save_state(state)
            return True
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def send_email(subject, alert):
    rule = alert.get("rule", {})
    agent = alert.get("agent", {})

    html_body = f"""
    <html>
    <body style="font-family:Arial;background:#f4f4f4;padding:20px;">
      <div style="max-width:600px;margin:auto;background:white;
                  border:1px solid #ddd;border-radius:8px;padding:24px;">
        <h2 style="color:#c0392b;">{safe(subject)}</h2>
        <table style="width:100%;border-collapse:collapse;">
          <tr><td><b>Rule ID</b></td><td>{safe(rule.get('id'))}</td></tr>
          <tr><td><b>Description</b></td><td>{safe(rule.get('description'))}</td></tr>
          <tr><td><b>Severity</b></td><td>{safe(rule.get('level'))}</td></tr>
          <tr><td><b>Agent</b></td><td>{safe(agent.get('name'))} (ID: {safe(agent.get('id'))})</td></tr>
          <tr><td><b>Timestamp</b></td><td>{safe(alert.get('timestamp'))}</td></tr>
        </table>
        <p style="color:#777;font-size:13px;margin-top:20px;">
          Automated notification from the OpenSOC Wazuh lab.
          Further repeats of this alert type are suppressed for 5 minutes.
        </p>
      </div>
    </body>
    </html>
    """

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = SENDER
    msg["To"] = ", ".join(RECIPIENTS)
    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP("localhost", timeout=20) as server:
        server.sendmail(SENDER, RECIPIENTS, msg.as_string())


def main():
    if len(sys.argv) < 2:
        raise RuntimeError("Missing alert JSON file argument")

    if not RECIPIENTS:
        raise RuntimeError("SOC_ALERT_RECIPIENTS is not set")

    with open(sys.argv[1]) as f:
        alert = json.load(f)

    rule_id = str(alert.get("rule", {}).get("id", ""))

    if rule_id in BRUTE_FORCE_RULES:
        if should_send("brute_force"):
            send_email("[WAZUH ALERT] SSH Brute Force Detected", alert)
    elif rule_id == DOS_RULE:
        if should_send("dos_flood"):
            send_email("[WAZUH ALERT] Possible DoS/Flood Detected", alert)
    # anything else: silently ignore, no email


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"custom-email-alert error: {error}", file=sys.stderr)
        sys.exit(1)
