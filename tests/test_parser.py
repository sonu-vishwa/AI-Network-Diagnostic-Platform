"""Unit tests for Cisco CLI parser in src/parser.py."""

import pytest
from src.parser import CiscoShowParser


def test_parser_interfaces():
    raw = """
    GigabitEthernet0/0 is up, line protocol is up
    GigabitEthernet0/1 is administratively down, line protocol is down
    FastEthernet0/10 is down, line protocol is down
    """
    parser = CiscoShowParser(raw)
    interfaces = parser.parse_interfaces()
    
    assert len(interfaces) == 3
    assert interfaces[0]["interface"] == "GigabitEthernet0/0"
    assert interfaces[0]["status"] == "up"
    assert interfaces[1]["status"] == "administratively down"


def test_parser_down_interfaces():
    raw = """
    GigabitEthernet0/0 is up, line protocol is up
    GigabitEthernet0/1 is administratively down, line protocol is down
    """
    parser = CiscoShowParser(raw)
    down = parser.parse_down_interfaces()
    
    assert len(down) == 1
    assert down[0]["interface"] == "GigabitEthernet0/1"


def test_parser_trunk_vlans():
    raw = """
    Port        Mode             Encapsulation  Status        Native vlan
    Fa0/24      on               802.1q         trunking      1

    Port        Vlans allowed on trunk
    Fa0/24      10,20,30-32
    """
    parser = CiscoShowParser(raw)
    trunks = parser.parse_trunk_allowed_vlans()
    
    assert "Fa0/24" in trunks
    assert trunks["Fa0/24"] == [10, 20, 30, 31, 32]


def test_parser_acls():
    raw = """
    Extended IP access list 101
      10 deny tcp 192.168.10.0 0.0.0.255 host 10.0.0.10 eq 80 (45 matches)
      20 permit ip any any (120 matches)
    """
    parser = CiscoShowParser(raw)
    acls = parser.parse_acls()
    
    assert len(acls) == 2
    assert acls[0]["action"] == "deny"
    assert acls[0]["protocol"] == "tcp"
    assert acls[1]["action"] == "permit"


def test_parser_empty_and_malformed():
    parser_empty = CiscoShowParser("")
    parsed_empty = parser_empty.parse_all()
    assert isinstance(parsed_empty, dict)
    assert parsed_empty["interfaces"] == []

    parser_junk = CiscoShowParser("Random non-cisco garbage *&$#@! 12345")
    parsed_junk = parser_junk.parse_all()
    assert isinstance(parsed_junk, dict)
