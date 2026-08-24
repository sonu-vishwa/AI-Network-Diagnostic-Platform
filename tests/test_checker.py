"""Unit tests for deterministic NetworkRuleChecker in src/checker.py."""

import pytest
from src.checker import NetworkRuleChecker


def test_interface_down_detection():
    show_output = (
        "GigabitEthernet0/0.10 is up, line protocol is up\n"
        "GigabitEthernet0/0.30 is administratively down, line protocol is down\n"
    )
    checker = NetworkRuleChecker(show_output=show_output)
    result = checker.run_all_checks()

    assert result["status"] == "ERRORS_DETECTED"
    assert result["error_count"] >= 1
    assert any(e["type"] == "INTERFACE_DOWN" and "GigabitEthernet0/0.30" in e["interface"] for e in result["errors"])


def test_duplicate_ip_detection():
    show_output = (
        "Switch# show logging\n"
        "%IP-4-DUP_ADDR: Duplicate address 192.168.1.100 on FastEthernet0/1, sourced by 0050.7966.6801\n"
    )
    checker = NetworkRuleChecker(show_output=show_output)
    result = checker.run_all_checks()

    assert result["status"] == "ERRORS_DETECTED"
    assert any(e["type"] == "DUPLICATE_IP" for e in result["errors"])


def test_missing_nat_overload():
    show_output = (
        "Router# show running-config | include ip nat\n"
        "ip nat inside source list 1 interface GigabitEthernet0/1\n"
    )
    checker = NetworkRuleChecker(show_output=show_output, concept_tag="NAT")
    result = checker.run_all_checks()

    assert result["status"] == "ERRORS_DETECTED"
    assert any(e["type"] == "MISSING_NAT_OVERLOAD" for e in result["errors"])


def test_acl_blocking_http():
    show_output = (
        "Extended IP access list 101\n"
        "  10 deny tcp 192.168.10.0 0.0.0.255 host 10.0.0.10 eq 80\n"
        "  20 permit ip any any\n"
    )
    checker = NetworkRuleChecker(show_output=show_output, concept_tag="ACL")
    result = checker.run_all_checks()

    assert result["status"] == "ERRORS_DETECTED"
    assert any(e["type"] == "ACL_BLOCKING_HTTP" for e in result["errors"])


def test_dhcp_pool_exhaustion():
    show_output = (
        "ip dhcp pool LAN_POOL\n"
        "  total addresses: 10\n"
        "  leased addresses: 10\n"
        "  free addresses: 0\n"
        "Current pool status: EXHAUSTED\n"
    )
    checker = NetworkRuleChecker(show_output=show_output, concept_tag="DHCP")
    result = checker.run_all_checks()

    assert result["status"] == "ERRORS_DETECTED"
    assert any(e["type"] == "DHCP_EXHAUSTION" for e in result["errors"])


def test_ospf_timer_mismatch():
    show_output = (
        "R1# show ip ospf interface GigabitEthernet0/0\n"
        "  Timer intervals configured, Hello 10, Dead 40\n"
        "R2# show ip ospf interface GigabitEthernet0/0\n"
        "  Timer intervals configured, Hello 20, Dead 80\n"
    )
    checker = NetworkRuleChecker(show_output=show_output, concept_tag="Routing")
    result = checker.run_all_checks()

    assert result["status"] == "ERRORS_DETECTED"
    assert any(e["type"] == "OSPF_TIMER_MISMATCH" for e in result["errors"])


def test_clean_output():
    show_output = (
        "GigabitEthernet0/0 is up, line protocol is up\n"
        "  Internet address is 192.168.1.1/24\n"
    )
    checker = NetworkRuleChecker(show_output=show_output)
    result = checker.run_all_checks()

    assert result["status"] == "CLEAN"
    assert result["error_count"] == 0


def test_gateway_mismatch_detection():
    show_output = (
        "Host PC3 IP Config:\n"
        "  IPv4 Address: 192.168.1.50\n"
        "  Default Gateway: 192.168.1.254\n"
        "Router R1 Gi0/0:\n"
        "  Internet address is 192.168.1.1/24\n"
    )
    checker = NetworkRuleChecker(show_output=show_output, concept_tag="Default Gateway")
    result = checker.run_all_checks()

    assert result["status"] == "ERRORS_DETECTED"
    assert any(e["type"] == "GATEWAY_MISMATCH" for e in result["errors"])


def test_missing_trunk_vlan():
    show_output = (
        "SW1# show interfaces trunk\n"
        "Port        Vlans allowed on trunk\n"
        "Fa0/24      10,30,40\n"
    )
    symptom = "Trunk link failing to carry VLAN 20 traffic"
    checker = NetworkRuleChecker(show_output=show_output, symptom=symptom, concept_tag="VLAN")
    result = checker.run_all_checks()

    assert result["status"] == "ERRORS_DETECTED"
    assert any(e["type"] == "TRUNK_VLAN_PRUNED" for e in result["errors"])


def test_static_route_unreachable_nexthop():
    show_output = (
        "ip route 172.16.0.0 255.255.0.0 10.0.0.5\n"
        "Next-hop 10.0.0.5 unreachable on local subnets\n"
    )
    checker = NetworkRuleChecker(show_output=show_output, concept_tag="Routing")
    result = checker.run_all_checks()

    assert result["status"] == "ERRORS_DETECTED"
    assert any(e["type"] == "STATIC_ROUTE_UNREACHABLE_NEXTHOP" for e in result["errors"])

