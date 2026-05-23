"""
ui/confidence_meter.py — Closira AI Workflow
Renders a Rich progress-bar style confidence display with colour-coded escalation risk.
"""

from __future__ import annotations

from rich.console import Console
from rich.text import Text

import config

console = Console()


class ConfidenceMeter:
    """Displays per-response confidence and escalation risk level."""

    BAR_WIDTH = 16  # total bar characters

    def display(self, confidence: float) -> None:
        """
        Render a compact confidence bar below the AI response.

        Parameters
        ----------
        confidence : float 0.0–1.0
        """
        confidence = max(0.0, min(1.0, confidence))
        pct = int(confidence * 100)
        filled = round(confidence * self.BAR_WIDTH)
        empty = self.BAR_WIDTH - filled

        bar_filled = "█" * filled
        bar_empty = "░" * empty

        # Colour based on confidence level
        if confidence >= 0.85:
            bar_color = "green"
            risk_label = "LOW"
            risk_color = "green"
        elif confidence >= config.ESCALATION_CONFIDENCE_THRESHOLD:
            bar_color = "yellow"
            risk_label = "MEDIUM"
            risk_color = "yellow"
        else:
            bar_color = "red"
            risk_label = "HIGH"
            risk_color = "bold red"

        # Build the meter line
        line = Text()
        line.append("  Confidence ", style="dim")
        line.append(bar_filled, style=bar_color)
        line.append(bar_empty, style="dim")
        line.append(f" {pct}%   ", style=bar_color)
        line.append("Escalation Risk: ", style="dim")
        line.append(risk_label, style=risk_color)

        console.print(line)
        console.print()
