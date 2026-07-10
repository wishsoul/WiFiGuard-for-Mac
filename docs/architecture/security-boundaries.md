# Security boundaries

WiFiGuard is a defensive, user-authorized inspection tool for the current
private network. It does not provide offensive-security capabilities. A
public IP is never an authorized scan target merely because it is reachable.

## Prohibited capability groups

The following capability groups are prohibited:

- public-IP scanning
- cross-subnet scanning
- active scanning of other clients on public WiFi
- password guessing
- WPS attempts
- WPA handshake capture/cracking
- deauthentication
- ARP spoofing
- DNS spoofing
- Evil Twin
- exploit execution
- default-credential testing
- arbitrary Nmap arguments
- arbitrary shell/rule code execution
- unapproved Helper/daemon/Network Extension/raw socket/packet capture
- unapproved external executable
- unapproved telemetry/data upload/cloud analysis
- storage of others' communication content
- scanning outside the current authorized private network

These prohibitions apply to product code, development utilities shipped with the
product, rule content, automation, and future integrations. Policy Gateway MUST
reject an operation that would enter any prohibited capability group.

## Approval boundary

An accepted ADR and an explicit Baseline update are required before any new
privileged helper, daemon, Network Extension, raw-socket use, packet capture,
external executable, telemetry, data upload, or cloud-analysis capability can
be considered. Approval documents a proposal; it does not override applicable
platform, privacy, authorization, or network-scope requirements.

## Data boundary

Evidence MUST be limited to data needed to explain the device, service, network,
or local configuration finding. The product MUST NOT retain communication
content belonging to other people. Reports and storage MUST preserve the same
authorization and minimization boundaries as collection.
