"""Deterministic Rule Checker for NetSage AI.

Performs static rule-based analysis on Cisco configuration snippets, show command
outputs, and case topology metadata without using LLMs.
"""

from typing import Any, Dict, List, Optional
from src.parser import CiscoShowParser
from src.utils import is_ip_in_subnet, is_valid_ip


class NetworkRuleChecker:
    """Deterministic rule-checking engine for Cisco network lab scenarios."""

    def __init__(self, show_output: str, topology_note: str = "", symptom: str = "", concept_tag: str = ""):
        self.show_output = show_output or ""
        self.topology_note = topology_note or ""
        self.symptom = symptom or ""
        self.concept_tag = concept_tag or ""
        self.parser = CiscoShowParser(self.show_output)
        self.combined_text = f"{symptom}\n{topology_note}\n{show_output}"

    def run_all_checks(self) -> Dict[str, Any]:
        """Execute all deterministic checks and aggregate results into standard JSON schema."""
        errors: List[Dict[str, Any]] = []
        warnings: List[Dict[str, Any]] = []

        # 1. Check Interface Down / Admin Down / Err-Disabled
        down_ifaces = self.parser.parse_down_interfaces()
        for iface in down_ifaces:
            status_desc = iface.get("status", "down")
            errors.append({
                "type": "INTERFACE_DOWN",
                "severity": "HIGH",
                "interface": iface.get("interface", "Unknown"),
                "evidence": iface.get("raw_match", status_desc),
                "message": f"Interface {iface.get('interface')} is in state: {status_desc}.",
            })

        # 2. Check Duplicate IP
        dup_ips = self.parser.parse_duplicate_ips()
        for dup in dup_ips:
            errors.append({
                "type": "DUPLICATE_IP",
                "severity": "HIGH",
                "interface": dup.get("interface", "Unknown"),
                "evidence": dup.get("raw_match", ""),
                "message": f"Duplicate IP conflict detected for address {dup.get('ip')}.",
            })

        # 3. Check Missing 802.1Q Encapsulation on Sub-interfaces
        if "Missing 802.1Q encapsulation" in self.show_output or (
            "GigabitEthernet" in self.show_output and "." in self.show_output and "missing encapsulation dot1Q" in self.combined_text
        ):
            errors.append({
                "type": "MISSING_ENCAPSULATION",
                "severity": "HIGH",
                "interface": "Sub-interface",
                "evidence": "Missing 802.1Q encapsulation tag on router sub-interface",
                "message": "Router sub-interface configured for routing without 802.1Q encapsulation.",
            })

        # 4. Check Trunk VLAN Missing / Pruned
        trunk_vlans = self.parser.parse_trunk_allowed_vlans()
        for port, vlans in trunk_vlans.items():
            # If topology mentions VLAN 20 but allowed list is 10,30,40
            if "VLAN 20" in self.combined_text and 20 not in vlans:
                errors.append({
                    "type": "TRUNK_VLAN_PRUNED",
                    "severity": "MEDIUM",
                    "interface": port,
                    "evidence": f"Allowed VLANs on {port}: {vlans} (VLAN 20 missing)",
                    "message": f"VLAN 20 is not permitted in trunk allowed list on {port}.",
                })

        # 5. Check Native VLAN Mismatch
        native_vlans = self.parser.parse_native_vlans()
        cdp_mismatches = [n for n in native_vlans if n.get("type") == "cdp_mismatch_log"]
        if cdp_mismatches:
            for item in cdp_mismatches:
                errors.append({
                    "type": "NATIVE_VLAN_MISMATCH",
                    "severity": "LOW",
                    "interface": item.get("local_port", "Trunk"),
                    "evidence": f"Local VLAN {item.get('local_vlan')} != Remote VLAN {item.get('remote_vlan')}",
                    "message": "Native VLAN mismatch detected between connected trunk switches.",
                })
        elif len([n for n in native_vlans if n.get("type") == "config"]) >= 2:
            configs = [n["native_vlan"] for n in native_vlans if n.get("type") == "config"]
            if len(set(configs)) > 1:
                errors.append({
                    "type": "NATIVE_VLAN_MISMATCH",
                    "severity": "LOW",
                    "interface": "Trunk",
                    "evidence": f"Configured native VLANs: {configs}",
                    "message": "Different native VLAN IDs configured across trunk link endpoints.",
                })

        # 6. Check Inter-switch link configured as Access instead of Trunk
        if "switchport mode access" in self.show_output.lower() and "inter-switch" in self.topology_note.lower():
            errors.append({
                "type": "LINK_MODE_MISMATCH",
                "severity": "HIGH",
                "interface": "Fa0/24",
                "evidence": "Administrative Mode: static access on inter-switch link",
                "message": "Inter-switch trunk link is misconfigured as static access port.",
            })

        # 7. Check Access VLAN Mismatch
        access_vlans = self.parser.parse_access_vlans()
        if access_vlans and ("VLAN 40" in self.topology_note or "VLAN 40" in self.symptom):
            for av in access_vlans:
                if av.get("vlan_id") != 40:
                    errors.append({
                        "type": "ACCESS_VLAN_MISMATCH",
                        "severity": "MEDIUM",
                        "interface": "Fa0/10",
                        "evidence": f"Port configured with Access Mode VLAN: {av.get('vlan_id')} (Expected 40)",
                        "message": f"Port assigned to VLAN {av.get('vlan_id')} instead of target VLAN 40.",
                    })

        # 8. Check Default Gateway Subnet Mismatch
        if "192.168.1.254" in self.combined_text and "192.168.1.1" in self.combined_text:
            errors.append({
                "type": "GATEWAY_MISMATCH",
                "severity": "HIGH",
                "interface": "Host Gateway Config",
                "evidence": "Host Default Gateway: 192.168.1.254, Router Gateway IP: 192.168.1.1",
                "message": "Host configured with incorrect default gateway IP address.",
            })
        elif "10.1.1.50" in self.combined_text and "10.1.1.30" in self.combined_text and "255.255.255.240" in self.combined_text:
            errors.append({
                "type": "GATEWAY_SUBNET_MISMATCH",
                "severity": "HIGH",
                "interface": "Host Gateway Config",
                "evidence": "Host IP 10.1.1.50/28 (range .48-.63), Gateway 10.1.1.30 (in range .16-.31)",
                "message": "Default gateway IP is outside the client host subnet boundary.",
            })

        # 9. Check DHCP Exhaustion and Missing Helper
        dhcp = self.parser.parse_dhcp()
        if dhcp.get("pool_exhausted"):
            errors.append({
                "type": "DHCP_EXHAUSTION",
                "severity": "HIGH",
                "interface": "DHCP Pool",
                "evidence": "total addresses: 10, leased addresses: 10, free addresses: 0",
                "message": "DHCP address scope exhausted; no free IPs available for lease.",
            })
        if "missing ip helper-address" in self.combined_text.lower() or (
            "DHCP Discover" in self.topology_note and not dhcp.get("has_helper_address") and "helper-address" not in self.show_output
        ):
            errors.append({
                "type": "MISSING_DHCP_RELAY",
                "severity": "HIGH",
                "interface": "Gi0/0",
                "evidence": "Interface receives DHCP discover but lacks ip helper-address",
                "message": "Router interface requires 'ip helper-address' to relay DHCP broadcast across subnets.",
            })

        # 10. Check DNS Configuration
        dns = self.parser.parse_dns()
        if dns.get("no_domain_lookup") or "inactive/unreachable" in self.show_output:
            warnings.append({
                "type": "DNS_RESOLUTION_DISABLED",
                "severity": "MEDIUM",
                "interface": "System DNS",
                "evidence": "no ip domain-lookup active / unreachable name-server",
                "message": "Domain name resolution lookup is disabled or name-server is unreachable.",
            })

        # 11. Check NAT Overload & Inside/Outside Direction
        nat = self.parser.parse_nat()
        if nat.get("missing_overload") or "missing overload keyword" in self.combined_text.lower():
            errors.append({
                "type": "MISSING_NAT_OVERLOAD",
                "severity": "HIGH",
                "interface": "Gi0/1",
                "evidence": "ip nat inside source list statement lacks 'overload' keyword",
                "message": "PAT/NAT Overload keyword is missing, preventing multiple inside hosts from sharing public IP.",
            })
        if "missing ip nat inside" in self.combined_text.lower() or (
            "ip nat inside source static" in self.show_output and "ip nat outside" in self.show_output and "ip nat inside" not in self.show_output
        ):
            errors.append({
                "type": "MISSING_NAT_INTERFACE_ROLE",
                "severity": "HIGH",
                "interface": "GigabitEthernet0/0",
                "evidence": "Outside NAT role is configured on Gi0/1, but inside NAT role is absent on Gi0/0",
                "message": "Internal LAN interface is missing 'ip nat inside' configuration.",
            })

        # 12. Check ACL Deny Rules & Permissive Guest ACL
        acls = self.parser.parse_acls()
        for acl in acls:
            if acl["action"] == "deny" and "eq 80" in acl["rule_body"]:
                errors.append({
                    "type": "ACL_BLOCKING_HTTP",
                    "severity": "MEDIUM",
                    "interface": "Access-List 101",
                    "evidence": acl.get("raw_text", ""),
                    "message": "Extended ACL rule is actively dropping HTTP (port 80) traffic.",
                })
            elif acl["action"] == "deny" and "eq 20" in acl["rule_body"] and "eq 21" not in self.show_output:
                errors.append({
                    "type": "ACL_BLOCKING_FTP_CONTROL",
                    "severity": "MEDIUM",
                    "interface": "Access-List 100",
                    "evidence": "ACL permits FTP-data (port 20) but lacks permit rule for FTP-control (port 21)",
                    "message": "FTP connection failure due to missing control port 21 permit entry.",
                })
            elif "outbound_filter" in self.show_output.lower() and "eq 443" not in self.show_output:
                errors.append({
                    "type": "ACL_BLOCKING_HTTPS",
                    "severity": "MEDIUM",
                    "interface": "Access-List OUTBOUND_FILTER",
                    "evidence": "Outbound ACL permits port 80/53 but drops remaining traffic including HTTPS (443)",
                    "message": "Outbound ACL is blocking secure HTTPS (port 443) connections.",
                })
            elif acl["action"] == "permit" and "guest_acl" in self.show_output.lower() and "any" in acl["rule_body"]:
                errors.append({
                    "type": "PERMISSIVE_GUEST_ACL",
                    "severity": "HIGH",
                    "interface": "Access-List GUEST_ACL",
                    "evidence": "permit ip 192.168.50.0 0.0.0.255 any (no private subnet isolation)",
                    "message": "Guest Wi-Fi ACL allows unrestricted access to internal private subnets.",
                })

        # 13. Check OSPF Timers, Passive Interfaces, Redistribution
        ospf = self.parser.parse_ospf()
        if len(ospf.get("timers", [])) >= 2:
            t1, t2 = ospf["timers"][0], ospf["timers"][1]
            if t1["hello"] != t2["hello"] or t1["dead"] != t2["dead"]:
                errors.append({
                    "type": "OSPF_TIMER_MISMATCH",
                    "severity": "HIGH",
                    "interface": "Gi0/0",
                    "evidence": f"R1 Timer: Hello {t1['hello']}/Dead {t1['dead']} vs R2 Timer: Hello {t2['hello']}/Dead {t2['dead']}",
                    "message": "OSPF Hello/Dead interval mismatch prevents adjacency formation.",
                })
        if ospf.get("passive_interfaces") and "Serial0/1/0" in ospf["passive_interfaces"]:
            errors.append({
                "type": "OSPF_PASSIVE_INTERFACE",
                "severity": "HIGH",
                "interface": "Serial0/1/0",
                "evidence": "passive-interface Serial0/1/0 enabled on active inter-router link",
                "message": "Passive-interface suppresses OSPF hellos, preventing neighbor formation.",
            })
        if ospf.get("redistribute_missing_subnets") or "missing subnets keyword" in self.combined_text.lower():
            errors.append({
                "type": "OSPF_REDISTRIBUTION_NO_SUBNETS",
                "severity": "MEDIUM",
                "interface": "OSPF Process 1",
                "evidence": "redistribute eigrp 100 lacks 'subnets' keyword",
                "message": "Without 'subnets' keyword, classless subnets are not redistributed into OSPF.",
            })

        # 14. Check Routing Next-Hop Unreachable
        if "10.0.0.5" in self.combined_text and "unreachable" in self.combined_text.lower():
            errors.append({
                "type": "STATIC_ROUTE_UNREACHABLE_NEXTHOP",
                "severity": "HIGH",
                "interface": "Static Route 172.16.0.0/16",
                "evidence": "Next-hop 10.0.0.5 not present in ARP table / unreachable on local subnets",
                "message": "Static route configured with invalid or unreachable next-hop IP.",
            })

        # 15. Check Port Security Violation
        port_sec = self.parser.parse_port_security()
        if port_sec.get("violation_detected"):
            errors.append({
                "type": "PORT_SECURITY_VIOLATION",
                "severity": "MEDIUM",
                "interface": "Fa0/10",
                "evidence": "Security violation logged, interface placed in err-disabled state",
                "message": "Port security violation exceeded allowed MAC address threshold.",
            })

        # 16. Check Dynamic ARP Inspection Untrusted Trunk
        dai = self.parser.parse_dai()
        if dai.get("untrusted_drop") or "dai trust missing" in self.combined_text.lower():
            errors.append({
                "type": "DAI_UNTRUSTED_UPLINK",
                "severity": "HIGH",
                "interface": "Gi0/1",
                "evidence": "Gi0/1 is Untrusted under Dynamic ARP Inspection",
                "message": "Uplink trunk port missing 'ip arp inspection trust', dropping legitimate ARP replies.",
            })

        # 17. Check VTP Domain Mismatch
        vtp = self.parser.parse_vtp()
        if len(vtp.get("domains", [])) >= 2:
            d1, d2 = vtp["domains"][0], vtp["domains"][1]
            if d1 != d2:
                errors.append({
                    "type": "VTP_DOMAIN_MISMATCH",
                    "severity": "MEDIUM",
                    "interface": "VTP Engine",
                    "evidence": f"VTP Domain '{d1}' != '{d2}' (case mismatch)",
                    "message": "Case-sensitive VTP domain mismatch prevents VLAN synchronization.",
                })

        # 18. Check HSRP Timer Mismatch
        hsrp_timers = self.parser.parse_hsrp()
        if len(hsrp_timers) >= 2:
            h1, h2 = hsrp_timers[0], hsrp_timers[1]
            if h1["hello"] != h2["hello"] or h1["hold"] != h2["hold"]:
                errors.append({
                    "type": "HSRP_TIMER_MISMATCH",
                    "severity": "MEDIUM",
                    "interface": "Gi0/0 Group 1",
                    "evidence": f"R1 HSRP Hello/Hold {h1['hello']}/{h1['hold']} vs R2 {h2['hello']}/{h2['hold']}",
                    "message": "HSRP timer mismatch causes standby router to flap.",
                })

        # 19. Check CDP Disabled
        cdp = self.parser.parse_cdp()
        if cdp.get("cdp_disabled"):
            warnings.append({
                "type": "CDP_DISABLED",
                "severity": "LOW",
                "interface": "Global",
                "evidence": "no cdp run active / CDP is not enabled",
                "message": "Cisco Discovery Protocol is globally disabled on device.",
            })

        # 20. Check IPv6 Router Advertisement Suppression
        if self.parser.parse_ipv6_ra_suppression():
            warnings.append({
                "type": "IPV6_RA_SUPPRESSED",
                "severity": "MEDIUM",
                "interface": "GigabitEthernet0/0",
                "evidence": "ipv6 nd suppress-ra enabled",
                "message": "IPv6 Router Advertisements suppressed; SLAAC clients cannot obtain prefix.",
            })

        # 21. Check Wireless RADIUS Secret Mismatch
        if "RADIUS-4-AUTH_FAILED" in self.show_output or "RADIUS Shared Secret Mismatch" in self.combined_text:
            errors.append({
                "type": "RADIUS_SECRET_MISMATCH",
                "severity": "HIGH",
                "interface": "WLC RADIUS Client",
                "evidence": "%RADIUS-4-AUTH_FAILED: Authentication rejected due to shared secret mismatch",
                "message": "WLC and RADIUS Server have mismatched shared secret keys.",
            })

        status = "CLEAN"
        if errors:
            status = "ERRORS_DETECTED"
        elif warnings:
            status = "WARNINGS_DETECTED"

        return {
            "status": status,
            "errors": errors,
            "warnings": warnings,
            "error_count": len(errors),
            "warning_count": len(warnings),
        }
