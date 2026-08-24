# NetSage AI: Test Plan & Validation Strategy

## 1. Objectives
Ensure all core subsystems (deterministic rule checker, Cisco CLI output parser, LLM client abstraction, schema validator, and audit logger) operate reliably without crashing on unexpected or malformed network data.

---

## 2. Test Suites Overview

### 2.1 `tests/test_checker.py`
- Verify interface administratively down detection.
- Verify duplicate IP conflict detection.
- Verify default gateway subnet mismatch detection.
- Verify trunk allowed VLAN missing/pruning detection.
- Verify NAT missing overload keyword detection.
- Verify ACL HTTP/HTTPS/FTP drop detection.
- Verify DHCP pool exhaustion & missing helper-address detection.
- Verify OSPF timer mismatch detection.

### 2.2 `tests/test_parser.py`
- Verify parsing of multi-line Cisco `show interfaces`.
- Verify extraction of trunk allowed VLAN ranges and native VLAN logs.
- Verify extraction of extended ACL rules.
- Verify handling of completely empty or malformed CLI logs without crashing.

### 2.3 `tests/test_diagnosis.py`
- Verify Pydantic schema validation for diagnostic output.
- Verify confidence clamping between `0.0` and `1.0`.
- Verify handling of malformed JSON strings.
- Verify fallback behavior when required fields are missing.

### 2.4 `tests/test_audit.py`
- Verify logging of `ACCEPTED`, `EDITED`, and `REJECTED` human decisions.
- Verify JSONL append integrity.
- Verify accurate calculation of agreement rate and correction rate formulas.

---

## 3. Running Automated Tests

Execute the full suite using pytest:
```bash
pytest -v
```
