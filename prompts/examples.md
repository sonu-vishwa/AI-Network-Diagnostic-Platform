# NetSage AI - Few-Shot Diagnostic Examples

Below are reference few-shot worked examples demonstrating how NetSage AI maps symptom and CLI evidence into structured diagnostic JSON.

---

### Example 1: Inter-VLAN Sub-Interface Administratively Down (High Confidence)

**Input Context**:
- Case ID: NET-001
- Symptom: PC1 cannot reach Server1 in VLAN 30
- Topology Note: PC1 on Fa0/1 (VLAN 10); Gateway on Router Sub-interface Gi0/0.10; Server1 on Gi0/0.30
- Show Outputs:
  ```text
  GigabitEthernet0/0.10 is up, line protocol is up
    Internet address is 192.168.10.1/24
  GigabitEthernet0/0.30 is administratively down, line protocol is down
    Internet address is 192.168.30.1/24
  ```
- Deterministic Findings: `INTERFACE_DOWN: Sub-interface GigabitEthernet0/0.30 is administratively down.`

**Target Structured JSON**:
```json
{
  "root_cause": "Sub-interface GigabitEthernet0/0.30 serving VLAN 30 is administratively disabled (shutdown).",
  "osi_layer": "Layer 3",
  "confidence": 0.98,
  "evidence": [
    "GigabitEthernet0/0.30 is administratively down, line protocol is down",
    "Deterministic rule checker flagged GigabitEthernet0/0.30 as shutdown"
  ],
  "next_command": "show ip interface brief",
  "fix_steps": [
    "configure terminal",
    "interface GigabitEthernet0/0.30",
    "no shutdown"
  ],
  "reasoning_summary": "While VLAN 10 gateway is active, VLAN 30 gateway sub-interface is administratively down, blocking all routed traffic into the 192.168.30.0/24 subnet.",
  "safety_note": "Ensure physical interface Gi0/0 is also up before bringing sub-interfaces online."
}
```

---

### Example 2: Dynamic NAT Overload Missing Keyword (High Confidence)

**Input Context**:
- Case ID: NET-006
- Symptom: Internal PCs cannot access external internet
- Topology Note: Router R1 WAN interface Gi0/1 connected to ISP; LAN on 192.168.1.0/24
- Show Outputs:
  ```text
  Router# show running-config | include ip nat
  ip nat inside source list 1 interface GigabitEthernet0/1
  access-list 1 permit 192.168.1.0 0.0.0.255
  ```
- Deterministic Findings: `MISSING_NAT_OVERLOAD: ip nat inside source list statement lacks overload keyword for PAT.`

**Target Structured JSON**:
```json
{
  "root_cause": "Dynamic NAT configuration is missing the 'overload' (PAT) keyword, causing single-address exhaustion after the first translation.",
  "osi_layer": "Layer 3",
  "confidence": 0.95,
  "evidence": [
    "ip nat inside source list 1 interface GigabitEthernet0/1 (lacks overload keyword)",
    "Rule checker detected single static pool mapping without port multiplexing"
  ],
  "next_command": "show ip nat translations",
  "fix_steps": [
    "configure terminal",
    "no ip nat inside source list 1 interface GigabitEthernet0/1",
    "ip nat inside source list 1 interface GigabitEthernet0/1 overload"
  ],
  "reasoning_summary": "Without the overload keyword, Cisco IOS maps only 1 internal host to the external interface IP, locking out subsequent client sessions.",
  "safety_note": "Clearing active translations (clear ip nat translation *) may briefly disrupt existing connections."
}
```

---

### Example 3: Incomplete Evidence / OSPF Adjacency (Medium Confidence)

**Input Context**:
- Case ID: NET-004
- Symptom: R1 and R2 fail to form OSPF adjacency
- Topology Note: R1 Gi0/0 (10.0.0.1/24) connected to R2 Gi0/0 (10.0.0.2/24) Area 0
- Show Outputs:
  ```text
  R1# show ip ospf interface GigabitEthernet0/0
    Timer intervals configured, Hello 10, Dead 40, Wait 40, Retransmit 5
  R2# show ip ospf interface GigabitEthernet0/0
    Timer intervals configured, Hello 20, Dead 80, Wait 80, Retransmit 5
  ```
- Deterministic Findings: `OSPF_TIMER_MISMATCH: Hello timer mismatch between R1 (10s) and R2 (20s).`

**Target Structured JSON**:
```json
{
  "root_cause": "OSPF Hello/Dead timer mismatch on GigabitEthernet0/0 between R1 (Hello 10, Dead 40) and R2 (Hello 20, Dead 80).",
  "osi_layer": "Layer 3",
  "confidence": 0.92,
  "evidence": [
    "R1 Hello 10, Dead 40",
    "R2 Hello 20, Dead 80",
    "OSPF neighbors must have matching Hello/Dead timer intervals to form 2-Way/Full state"
  ],
  "next_command": "show ip ospf neighbor",
  "fix_steps": [
    "configure terminal",
    "interface GigabitEthernet0/0",
    "ip ospf hello-interval 10",
    "ip ospf dead-interval 40"
  ],
  "reasoning_summary": "OSPF requires identical hello and dead timer intervals in the Hello packet payload to negotiate adjacency across shared broadcast segments.",
  "safety_note": "Apply timer adjustments during maintenance windows to prevent transient adjacency flaps."
}
```
