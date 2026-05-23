"""
utils/sop_loader.py — Closira AI Workflow
Loads and validates SOP JSON files from the sops/ directory.
Also converts SOP dicts to a human-readable text block for prompt injection.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import config


class SOPError(ValueError):
    """Raised when an SOP file cannot be loaded or is malformed."""


def list_sops() -> list[str]:
    """Return sorted list of SOP filenames (basenames only) in config.SOP_DIR."""
    sop_dir = Path(config.SOP_DIR)
    if not sop_dir.exists():
        raise SOPError(f"SOP directory '{config.SOP_DIR}' does not exist.")
    files = sorted(f.name for f in sop_dir.glob("*.json"))
    if not files:
        raise SOPError(f"No SOP JSON files found in '{config.SOP_DIR}'.")
    return files


def load_sop(filename: str) -> dict:
    """
    Load and return an SOP from a JSON file.

    Parameters
    ----------
    filename : basename only (e.g. 'bloom_aesthetics.json')
    """
    path = Path(config.SOP_DIR) / filename
    if not path.exists():
        raise SOPError(f"SOP file not found: {path}")
    try:
        with open(path, encoding="utf-8") as f:
            sop = json.load(f)
    except json.JSONDecodeError as exc:
        raise SOPError(f"Failed to parse SOP file '{filename}': {exc}")

    _validate_sop(sop, filename)
    return sop


def sop_to_text(sop: dict) -> str:
    """
    Convert an SOP dict to a compact, human-readable text block
    suitable for injection into a system prompt.
    """
    lines: list[str] = []

    lines.append(f"Business: {sop.get('business_name', 'Unknown')}")
    if "location" in sop:
        lines.append(f"Location: {sop['location']}")
    if "hours" in sop:
        lines.append(f"Operating Hours: {sop['hours']}")
    if "tagline" in sop:
        lines.append(f"Description: {sop['tagline']}")
    if "cuisine" in sop:
        lines.append(f"Cuisine: {sop['cuisine']}")

    # Services / Plans
    services = sop.get("services") or sop.get("plans", [])
    if services:
        lines.append("\nServices / Plans:")
        for svc in services:
            name = svc.get("name", "Unnamed")
            price = svc.get("price_from") or svc.get("price_per_month")
            currency = svc.get("currency", "")
            desc = svc.get("description") or svc.get("note", "")
            seats = svc.get("seats")
            features = svc.get("features", [])

            if price is not None and price == 0:
                price_str = "Free"
            elif price is not None:
                price_str = f"From {currency}{price}"
            else:
                price_str = "Custom pricing"

            line = f"  • {name}: {price_str}"
            if seats:
                line += f" | Up to {seats} seats"
            lines.append(line)
            if desc:
                lines.append(f"    {desc}")
            if features:
                lines.append(f"    Features: {', '.join(features)}")

    # Trial
    if "trial" in sop:
        t = sop["trial"]
        if t.get("available"):
            lines.append(
                f"\nFree Trial: {t.get('duration_days', 14)} days, "
                f"{'no' if not t.get('card_required') else ''} credit card required."
            )

    # Menu (restaurant)
    if "menu" in sop:
        m = sop["menu"]
        lines.append(
            f"\nMenu: Starters from £{m.get('starters_from', '?')}, "
            f"Mains from £{m.get('mains_from', '?')}, "
            f"Desserts from £{m.get('desserts_from', '?')}."
        )
        if "note" in m:
            lines.append(f"  {m['note']}")

    # Booking
    if "booking" in sop:
        b = sop["booking"]
        channels = b.get("channels", [])
        lines.append(f"\nBooking: Via {', '.join(channels)}.")
        if "url" in b:
            lines.append(f"  Book online: {b['url']}")
        if "whatsapp" in b:
            lines.append(f"  WhatsApp: {b['whatsapp']}")
        if "phone" in b:
            lines.append(f"  Phone: {b['phone']}")
        if "email" in b or "sales_email" in b:
            lines.append(f"  Email: {b.get('email') or b.get('sales_email')}")
        if "cancellation_policy" in b:
            lines.append(f"  Cancellation: {b['cancellation_policy']}")

    # Aftercare (aesthetics)
    if "aftercare" in sop:
        lines.append("\nAftercare Instructions:")
        for key, val in sop["aftercare"].items():
            lines.append(f"  • {key.title()}: {val}")

    # Integrations (SaaS)
    if "integrations" in sop:
        lines.append(f"\nIntegrations: {', '.join(sop['integrations'])}.")

    # Team
    if "team" in sop:
        lines.append(f"\nOur Team: {sop['team'].get('description', '')}")

    # Escalation triggers
    escalate = sop.get("escalate_if", [])
    if escalate:
        lines.append(f"\nEscalate immediately for: {', '.join(escalate)}.")

    return "\n".join(lines)


# ── Internal ──────────────────────────────────────────────────────────────────

def _validate_sop(sop: dict, filename: str) -> None:
    """Check required fields exist."""
    required = ["business_name"]
    for field in required:
        if field not in sop:
            raise SOPError(
                f"SOP file '{filename}' is missing required field: '{field}'"
            )
