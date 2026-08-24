"""Cisco IOS show-command output parser for NetSage AI.

Provides resilient regex-based parsing across interfaces, VLANs, ACLs, NAT,
DHCP, OSPF, routing, and device status outputs without crashing on malformed logs.
"""

import re
from typing import Any, Dict, List, Optional


class CiscoShowParser:
    """Parser for Cisco CLI show command outputs and configuration snippets."""

    def __init__(self, raw_text: str = ""):
        self.raw_text = raw_text or ""

    def parse_all(self) -> Dict[str, Any]:
        """Run all parsing extractions and return aggregated structured dictionary."""
        return {
            "interfaces": self.parse_interfaces(),
            "down_interfaces": self.parse_down_interfaces(),
            "vlans_allowed_on_trunk": self.parse_trunk_allowed_vlans(),
            "native_vlans": self.parse_native_vlans(),
            "access_vlans": self.parse_access_vlans(),
            "switchport_modes": self.parse_switchport_modes(),
            "acls": self.parse_acls(),
            "nat_config": self.parse_nat(),
            "ospf_config": self.parse_ospf(),
            "dhcp_config": self.parse_dhcp(),
            "dns_config": self.parse_dns(),
            "ip_addresses": self.parse_ip_addresses(),
            "duplicate_ips": self.parse_duplicate_ips(),
            "port_security": self.parse_port_security(),
            "dai_status": self.parse_dai(),
            "vtp_status": self.parse_vtp(),
            "hsrp_timers": self.parse_hsrp(),
            "cdp_status": self.parse_cdp(),
            "ipv6_ra_suppressed": self.parse_ipv6_ra_suppression(),
        }

    def parse_interfaces(self) -> List[Dict[str, str]]:
        """Extract interface names and their administrative / line protocol status."""
        results = []
        # Matches e.g. "GigabitEthernet0/0.10 is up, line protocol is up" or "Vlan1 is administratively down"
        pattern = re.compile(
            r"([A-Za-z0-9/\.]+)\s+is\s+(administratively down|up|down),\s*line protocol is\s+(up|down)",
            re.IGNORECASE,
        )
        for match in pattern.finditer(self.raw_text):
            results.append({
                "interface": match.group(1),
                "status": match.group(2).lower(),
                "line_protocol": match.group(3).lower(),
                "raw_match": match.group(0),
            })
        return results

    def parse_down_interfaces(self) -> List[Dict[str, str]]:
        """Find interfaces that are administratively down or err-disabled."""
        down_list = []
        # Check standard admin down
        for iface in self.parse_interfaces():
            if "administratively down" in iface["status"] or iface["line_protocol"] == "down":
                down_list.append(iface)

        # Check err-disabled status e.g., "Fa0/10 Staff-Desk err-disabled 10"
        err_pattern = re.compile(r"([A-Za-z0-9/\.]+)\s+.*?err-disabled", re.IGNORECASE)
        for match in err_pattern.finditer(self.raw_text):
            iface_name = match.group(1)
            if not any(d.get("interface") == iface_name for d in down_list):
                down_list.append({
                    "interface": iface_name,
                    "status": "err-disabled",
                    "line_protocol": "down",
                    "raw_match": match.group(0),
                })
        return down_list

    def parse_trunk_allowed_vlans(self) -> Dict[str, List[int]]:
        """Extract allowed VLAN lists on trunk ports."""
        trunk_vlans: Dict[str, List[int]] = {}
        # Pattern for: Port Vlans allowed on trunk \n Fa0/24 10,30,40
        match = re.search(
            r"Vlans allowed on trunk\s*\n\s*([A-Za-z0-9/\.]+)\s+([\d,\s\-]+)",
            self.raw_text,
            re.IGNORECASE,
        )
        if match:
            port = match.group(1)
            vlan_str = match.group(2).strip()
            vlan_ids = []
            for item in re.split(r"[,\s]+", vlan_str):
                if "-" in item:
                    try:
                        start, end = map(int, item.split("-"))
                        vlan_ids.extend(range(start, end + 1))
                    except ValueError:
                        pass
                elif item.isdigit():
                    vlan_ids.append(int(item))
            trunk_vlans[port] = vlan_ids
        return trunk_vlans

    def parse_native_vlans(self) -> List[Dict[str, Any]]:
        """Extract native VLAN configurations or CDP mismatch logs."""
        results = []
        # Check 'switchport trunk native vlan 10' or show interface trunk table
        pattern = re.compile(r"switchport trunk native vlan\s+(\d+)", re.IGNORECASE)
        for match in pattern.finditer(self.raw_text):
            results.append({"native_vlan": int(match.group(1)), "type": "config"})

        # Check CDP native vlan mismatch warning
        mismatch_match = re.search(
            r"Native VLAN mismatch discovered on\s+([A-Za-z0-9/\.]+)\s*\((\d+)\),\s*with\s+([A-Za-z0-9/\.]+)\s*\((\d+)\)",
            self.raw_text,
            re.IGNORECASE,
        )
        if mismatch_match:
            results.append({
                "type": "cdp_mismatch_log",
                "local_port": mismatch_match.group(1),
                "local_vlan": int(mismatch_match.group(2)),
                "remote_port": mismatch_match.group(3),
                "remote_vlan": int(mismatch_match.group(4)),
            })
        return results

    def parse_access_vlans(self) -> List[Dict[str, Any]]:
        """Extract access mode VLAN configurations."""
        results = []
        pattern = re.compile(r"switchport access vlan\s+(\d+)", re.IGNORECASE)
        for match in pattern.finditer(self.raw_text):
            results.append({"vlan_id": int(match.group(1))})
        
        mode_vlan = re.compile(r"Access Mode VLAN:\s*(\d+)", re.IGNORECASE)
        for match in mode_vlan.finditer(self.raw_text):
            results.append({"vlan_id": int(match.group(1))})
        return results

    def parse_switchport_modes(self) -> List[Dict[str, str]]:
        """Extract switchport administrative and operational modes."""
        modes = []
        pattern = re.compile(
            r"([A-Za-z0-9/\.]+)\s*#?\s*show interfaces.*?switchport.*?Administrative Mode:\s*([a-zA-Z\s]+)",
            re.DOTALL | re.IGNORECASE,
        )
        # Simpler inline check
        for block in self.raw_text.split("show interfaces"):
            mode_match = re.search(r"Administrative Mode:\s*([a-zA-Z\s]+)", block, re.IGNORECASE)
            if mode_match:
                modes.append({"mode": mode_match.group(1).strip()})
        return modes

    def parse_acls(self) -> List[Dict[str, Any]]:
        """Extract ACL definitions and match counts."""
        acls = []
        # Matches e.g. "10 deny tcp 192.168.10.0 0.0.0.255 host 10.0.0.10 eq 80"
        rule_pattern = re.compile(
            r"(?:(\d+)\s+)?(permit|deny)\s+(tcp|udp|ip|icmp)\s+(.*?)(?:\s*\((?:\d+\s+matches)?\))?$",
            re.MULTILINE | re.IGNORECASE,
        )
        for match in rule_pattern.finditer(self.raw_text):
            acls.append({
                "seq": match.group(1) or "",
                "action": match.group(2).lower(),
                "protocol": match.group(3).lower(),
                "rule_body": match.group(4).strip(),
                "raw_text": match.group(0).strip(),
            })
        return acls

    def parse_nat(self) -> Dict[str, Any]:
        """Extract NAT configuration and dynamic overload settings."""
        has_nat_statement = "ip nat" in self.raw_text.lower()
        has_overload = bool(re.search(r"ip nat inside source list .*? overload", self.raw_text, re.IGNORECASE))
        has_inside_interface = "ip nat inside" in self.raw_text
        has_outside_interface = "ip nat outside" in self.raw_text
        
        # Check missing overload on dynamic NAT list statement
        missing_overload = False
        nat_list_match = re.search(
            r"ip nat inside source list\s+\d+\s+interface\s+[A-Za-z0-9/\.]+(?!\s*overload)",
            self.raw_text,
            re.IGNORECASE,
        )
        if nat_list_match and "overload" not in nat_list_match.group(0):
            missing_overload = True

        return {
            "has_nat_statement": has_nat_statement,
            "has_overload": has_overload,
            "missing_overload": missing_overload,
            "has_inside_interface": has_inside_interface,
            "has_outside_interface": has_outside_interface,
        }

    def parse_ospf(self) -> Dict[str, Any]:
        """Extract OSPF timers, passive interfaces, and redistribution."""
        hello_dead_matches = re.findall(
            r"Timer intervals configured,\s*Hello\s*(\d+),\s*Dead\s*(\d+)",
            self.raw_text,
            re.IGNORECASE,
        )
        timers = [{"hello": int(h), "dead": int(d)} for h, d in hello_dead_matches]
        
        passive_matches = re.findall(r"passive-interface\s+([A-Za-z0-9/\.]+)", self.raw_text, re.IGNORECASE)
        
        # Check redistribute without subnets
        redistribute_no_subnets = False
        if re.search(r"redistribute\s+eigrp\s+\d+(?!\s*subnets)", self.raw_text, re.IGNORECASE):
            redistribute_no_subnets = True

        return {
            "timers": timers,
            "passive_interfaces": passive_matches,
            "redistribute_missing_subnets": redistribute_no_subnets,
        }

    def parse_dhcp(self) -> Dict[str, Any]:
        """Extract DHCP pool utilization, helper addresses, and exhaustion."""
        is_exhausted = False
        if "free addresses: 0" in self.raw_text or "EXHAUSTED" in self.raw_text:
            is_exhausted = True
        
        has_helper = "ip helper-address" in self.raw_text
        return {
            "pool_exhausted": is_exhausted,
            "has_helper_address": has_helper,
        }

    def parse_dns(self) -> Dict[str, Any]:
        """Extract DNS domain lookup and name-server status."""
        no_domain_lookup = "no ip domain-lookup" in self.raw_text
        has_name_server = bool(re.search(r"ip name-server\s+([0-9\.]+)", self.raw_text))
        return {
            "no_domain_lookup": no_domain_lookup,
            "has_name_server": has_name_server,
        }

    def parse_ip_addresses(self) -> List[str]:
        """Extract all IPv4 addresses found in the text."""
        return re.findall(r"\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b", self.raw_text)

    def parse_duplicate_ips(self) -> List[Dict[str, str]]:
        """Detect duplicate IP syslog messages."""
        results = []
        dup_pattern = re.compile(
            r"%IP-4-DUP_ADDR:\s*Duplicate address\s+([0-9\.]+)\s+on\s+([A-Za-z0-9/\.]+)",
            re.IGNORECASE,
        )
        for match in dup_pattern.finditer(self.raw_text):
            results.append({
                "ip": match.group(1),
                "interface": match.group(2),
                "raw_match": match.group(0),
            })
        return results

    def parse_port_security(self) -> Dict[str, Any]:
        """Detect port-security violations."""
        has_violation = "%PORT_SECURITY-2-PSECURE_VIOLATION" in self.raw_text or "err-disabled" in self.raw_text
        return {"violation_detected": has_violation}

    def parse_dai(self) -> Dict[str, Any]:
        """Detect Dynamic ARP Inspection untrusted drops."""
        untrusted_drop = "Untrusted" in self.raw_text and ("SW_DAI" in self.raw_text or "arp inspection" in self.raw_text.lower())
        return {"untrusted_drop": untrusted_drop}

    def parse_vtp(self) -> Dict[str, Any]:
        """Detect VTP domain names."""
        domains = re.findall(r"VTP Domain Name:\s*([^\r\n]+)", self.raw_text)
        return {"domains": [d.strip() for d in domains]}

    def parse_hsrp(self) -> List[Dict[str, int]]:
        """Extract HSRP hello and hold timers."""
        results = []
        matches = re.findall(r"Hello time\s*(\d+)\s*sec,\s*hold time\s*(\d+)\s*sec", self.raw_text, re.IGNORECASE)
        for h, hd in matches:
            results.append({"hello": int(h), "hold": int(hd)})
        return results

    def parse_cdp(self) -> Dict[str, Any]:
        """Detect CDP status."""
        cdp_disabled = "no cdp run" in self.raw_text or "% CDP is not enabled" in self.raw_text
        return {"cdp_disabled": cdp_disabled}

    def parse_ipv6_ra_suppression(self) -> bool:
        """Detect IPv6 router advertisement suppression."""
        return "ipv6 nd suppress-ra" in self.raw_text
