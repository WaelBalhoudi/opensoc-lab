# Incident Report — SSH Brute Force

| | |
|---|---|
| **Target** | Linux endpoint, `10.10.10.20`, SSH (port 22) |
| **Source** | Kali Linux, `192.168.14.130` |
| **Tool** | Hydra (`hydra -l labtest -P passwords.txt ssh://10.10.10.20`) |
| **Detected by** | Wazuh agent on target host (`/var/log/auth.log`) |
| **Highest severity reached** | Level 12 (rule `40112`) |

## Summary

A dictionary-based brute-force attack against the SSH service on the Linux
endpoint was simulated using Hydra, authenticating against a test account
(`labtest`) created specifically for this exercise, with a wordlist of
incorrect passwords followed by the real one. The attack was detected
immediately and classified correctly by Wazuh's stock SSH ruleset, with no
custom detection logic required.

## Timeline / Observed

- A burst of failed SSH authentication attempts against `labtest` from a
  single source, several seconds apart
- Rule `5760` fired once per failed attempt (raw signal)
- Rule `5551` / `5763` fired once the frequency threshold for "multiple
  failures in a short window" was crossed — Wazuh's built-in brute-force
  detection
- Rule `40112` ("multiple authentication failures followed by a success")
  fired once the final, correct password succeeded — the single alert that
  best captures the actual shape of this attack

![Brute-force alert cascade](../screenshots/12-ssh-bruteforce-alert-cascade.png)

## Analysis

The pattern — many rapid failures from one source against one account,
followed by a success — is the textbook signature of a dictionary attack, as
opposed to, say, a user mistyping their password a couple of times. The
detecting element of the chain is the Wazuh agent installed directly on the
target host: it reads the host's own authentication log, which is the most
direct and reliable witness to this kind of attack (see
[`docs/detection-matrix.md`](../docs/detection-matrix.md) for why host logs
work for this scenario specifically and not for the DoS scenario).

## Impact

In this controlled test, impact was limited to the compromise of the
purpose-built `labtest` account, configured with a deliberately weak
password. In an uncontrolled scenario, a successful brute force of this kind
grants full access to whatever account was targeted.

## Recommendation

- **Automated lockout.** Either `fail2ban`, or Wazuh's native Active Response
  tied to rule `5763`, to automatically block a source IP after repeated
  failures rather than only alerting on it.
- **Rate limiting at the perimeter.** A pfSense rule capping new SSH
  connection attempts per source per minute, independent of what the host
  itself does.
- **Reduce the attack surface.** Key-based authentication instead of
  passwords removes this entire attack class; if password auth must stay
  available, enforce a real complexity/length policy.
