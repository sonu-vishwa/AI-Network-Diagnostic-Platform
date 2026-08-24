# NetSage AI: Model Audit Log & Responsible AI Report

## 1. Agreement & Correction Metrics

NetSage AI explicitly separates **statistical AI confidence** from **empirical human-AI agreement**.

- **Total Reviewed Cases**: Number of cases acted upon by a human engineer.
- **Agreement Rate (%)**:
  $$\text{Agreement Rate} = \frac{\text{Accepted Cases}}{\text{Total Reviewed Cases}} \times 100$$
- **Human Correction Rate (%)**:
  $$\text{Correction Rate} = \frac{\text{Edited Cases} + \text{Rejected Cases}}{\text{Total Reviewed Cases}} \times 100$$

> [!IMPORTANT]
> **Safety Principle**: High model confidence (e.g. 0.95) does not guarantee correctness. The human reviewer is the final authoritative gate.

---

## 2. Documented AI Human-in-the-Loop Override Cases

Below is the documented record of cases where human review caught, edited, or rejected AI-suggested network remediations:

| Case ID | Concept | Reported Symptom | AI Initial Diagnosis / Proposed Fix | Human Decision | Reason for Override & Human Correction |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **NET-006** | NAT | Internal PCs cannot access external internet | AI identified missing overload keyword but proposed applying `ip nat inside source list 1 interface Gi0/1 overload` without first removing the old non-overloaded statement. | **EDITED** | Cisco IOS requires negating (`no ip nat ...`) the prior static pool binding before applying the overload statement, and clearing the active table with `clear ip nat translation *`. |
| **NET-007** | Wireless / ACL | Guest Wi-Fi users can access internal private servers | AI diagnosed routing table issues and suggested deleting the default route (`no ip route 192.168.50.0 255.255.255.0`). | **REJECTED** | Deleting the route would break guest internet connectivity entirely. The proper fix was tightening `GUEST_ACL` on the router sub-interface to deny RFC 1918 subnets before permitting general internet. |
| **NET-016** | ACL | FTP connection to File Server timing out | AI suggested appending `access-list 100 permit tcp ... eq 21` using global numbered ACL syntax. | **EDITED** | Standard numbered ACL appends place the rule after the existing `deny ip any any` rule, rendering it ineffective. Human edited to use named ACL with explicit sequence number `15`. |
| **NET-015** | Routing | Static route traffic dropping towards 172.16.0.0/16 | AI diagnosed interface shutdown instead of next-hop unreachability. | **EDITED** | Interface was UP, but next-hop IP `10.0.0.5` had an incomplete ARP entry. Replaced with valid next-hop `10.0.0.2`. |
| **NET-026** | Security | Switch port in err-disabled state after connecting second device | AI proposed only increasing the max MAC count without clearing the err-disabled state. | **EDITED** | Merely changing MAC count leaves the interface down. Human added `shutdown` followed by `no shutdown` to recover the port from err-disabled state. |

---

## 3. Summary of Sample Audit Trail (`logs/audit_log.jsonl`)

- **Sample Records Loaded**: 6
- **Accepted**: 3 (50.0%)
- **Edited**: 2 (33.3%)
- **Rejected**: 1 (16.7%)
- **AI-Human Agreement Rate**: 50.0%
- **Human Correction Rate**: 50.0%
- **Status of Data**: *All initial records are flagged with `"is_sample": true` for demonstration until physical lab verification is performed by students.*
