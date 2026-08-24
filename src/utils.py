"""Utility functions for NetSage AI."""

import json
import re
import ipaddress
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"
PROMPTS_DIR = BASE_DIR / "prompts"
DOCS_DIR = BASE_DIR / "docs"

# Ensure directories exist
for directory in [DATA_DIR, LOGS_DIR, PROMPTS_DIR, DOCS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)


def get_base_dir() -> Path:
    """Return project root directory."""
    return BASE_DIR


def is_valid_ip(ip_str: str) -> bool:
    """Check if string is a valid IPv4 address."""
    try:
        ipaddress.IPv4Address(ip_str.strip())
        return True
    except (ipaddress.AddressValueError, ValueError):
        return False


def is_valid_ipv4_network(network_str: str) -> bool:
    """Check if string is a valid IPv4 CIDR network."""
    try:
        ipaddress.IPv4Network(network_str.strip(), strict=False)
        return True
    except (ipaddress.AddressValueError, ipaddress.NetmaskValueError, ValueError):
        return False


def is_ip_in_subnet(ip_str: str, subnet_cidr: str) -> bool:
    """Verify whether an IP address belongs to a specified CIDR subnet."""
    try:
        ip = ipaddress.IPv4Address(ip_str.strip())
        net = ipaddress.IPv4Network(subnet_cidr.strip(), strict=False)
        return ip in net
    except Exception:
        return False


def mask_to_cidr(mask_str: str) -> Optional[int]:
    """Convert dotted decimal subnet mask to CIDR prefix length."""
    try:
        return ipaddress.IPv4Network(f"0.0.0.0/{mask_str.strip()}").prefixlen
    except Exception:
        return None


def clean_json_string(raw_text: str) -> str:
    """Extract and sanitize JSON block from LLM response text."""
    if not raw_text:
        return "{}"
    
    # Strip code fences if present
    text = raw_text.strip()
    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if match:
        return match.group(1).strip()

    # Direct curly brace match
    brace_match = re.search(r"(\{.*\})", text, re.DOTALL)
    if brace_match:
        return brace_match.group(1).strip()

    return text


def safe_json_loads(raw_text: str, default: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Safely parse JSON text with robust fallback."""
    if default is None:
        default = {}
    try:
        cleaned = clean_json_string(raw_text)
        return json.loads(cleaned)
    except Exception:
        return default
