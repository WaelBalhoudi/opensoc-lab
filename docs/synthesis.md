# Synthesis — Why All Three Layers Were Necessary

A SIEM without an IDS would have had zero visibility into the SYN flood: that
attack leaves no trace in any host's application log, since every individual
packet is technically valid TCP — it's only visible as a volume/timing
anomaly across the network, which is exactly what an IDS is built to see. An
IDS without a SIEM, on the other hand, would have caught the flood but had no
way to correlate it against the brute-force attempt happening on a different
host, nor any way to centralize both into one timeline for an analyst to
read. The SIEM is also what turns a raw stream of Suricata JSON into
classified, leveled alerts an analyst can actually act on — without it, this
project's main technical contribution (the custom frequency rule that turns
flood noise into one real alert) wouldn't exist, since there'd be no rule
engine to attach it to.

pfSense's contribution is easy to undervalue because it doesn't "detect"
anything in the way Suricata or Wazuh do — but it's what makes the rest of
the chain meaningful. By segmenting the attacker's network from the internal
LAN, it defines the trust boundary the whole lab is built around, logs
inbound connection attempts before they ever reach a target host, and — in
this specific build — hosts the IDS sensor itself at exactly the point where
it can see traffic crossing that boundary regardless of which physical
machine the destination lives on. Remove pfSense, and there's no clean
place left to put the sensor, no record of what was blocked versus allowed,
and no segmentation story to tell at all.
