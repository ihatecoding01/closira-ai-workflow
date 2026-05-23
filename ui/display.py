"""
ui/display.py — Closira AI Workflow
Rich-powered terminal display. Colour-coded panels, message roles, and session summary.

Colour scheme:
  Customer  → cyan         [YOU]
  Aria      → green        [ARIA]
  Escalated → bold red     [⚠ ESCALATED]
  System    → yellow       [SYSTEM]
  Intent    → dim white    [Intent badge]
"""

from __future__ import annotations

from rich.columns import Columns
from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich.text import Text

console = Console()

# SOP filename → display name mapping (populated from list_sops())
_DISPLAY_NAMES: dict[str, str] = {}


class Display:
    """All terminal output lives here. No print() calls outside this class."""

    # ── Header / Session ──────────────────────────────────────────────────────

    def show_header(self, title: str = "CLOSIRA AI — Customer Support") -> None:
        """Show the application banner."""
        console.print()
        console.print(
            Panel(
                Text(title, justify="center", style="bold white"),
                border_style="bright_blue",
                padding=(1, 4),
            )
        )
        console.print()

    def show_session_info(self, sop: dict, session_id: str) -> None:
        """Show session metadata after business is selected."""
        import config

        business = sop.get("business_name", "Unknown Business")
        table = Table.grid(padding=(0, 2))
        table.add_column(style="dim", justify="right")
        table.add_column(style="bold")

        table.add_row("Selected Business:", f"[cyan]{business}[/cyan]")
        table.add_row("Session ID:", f"[dim]{session_id}[/dim]")
        table.add_row("Model:", f"[dim]{config.MODEL}[/dim]")
        table.add_row("Agent:", "[green]Aria[/green]")

        console.print(Panel(table, border_style="dim blue", title="[dim]Session Info[/dim]"))

    def show_business_selector(self, sop_files: list[str]) -> None:
        """Render the business selector list."""
        from utils.sop_loader import load_sop

        console.print(Rule("[bold]Choose a Business SOP[/bold]", style="blue"))
        console.print()

        for i, filename in enumerate(sop_files, 1):
            try:
                sop = load_sop(filename)
                name = sop.get("business_name", filename)
                location = sop.get("location", "")
            except Exception:
                name = filename
                location = ""

            num = Text(f"  [{i}]  ", style="bold cyan")
            label = Text(name, style="bold white")
            loc = Text(f"  {location}", style="dim") if location else Text("")

            row = Text()
            row.append_text(num)
            row.append_text(label)
            row.append_text(loc)
            console.print(row)

        console.print()

    # ── Messages ──────────────────────────────────────────────────────────────

    def show_customer_message(self, message: str, demo: bool = False) -> None:
        """Display a customer message (cyan, [YOU] label)."""
        prefix = "[dim][Demo][/dim] " if demo else ""
        console.print(
            f"\n  [bold cyan][YOU][/bold cyan]  {prefix}[cyan]{message}[/cyan]"
        )

    def show_aria_message(self, message: str) -> None:
        """Display Aria's response (green, [ARIA] label) — no typing effect."""
        console.print(f"\n  [bold green][ARIA][/bold green]  [green]{message}[/green]\n")

    def show_escalation_message(self, message: str) -> None:
        """Display the escalation handoff message in bold red panel."""
        console.print()
        console.print(
            Panel(
                Text(f"⚠  {message}", style="bold red"),
                title="[bold red][⚠ ESCALATED][/bold red]",
                border_style="red",
                padding=(1, 2),
            )
        )
        console.print()

    def show_system(self, message: str) -> None:
        """Display a system/status message in yellow."""
        console.print(f"  [yellow][SYSTEM][/yellow]  {message}")

    def show_intent_badge(self, intent: str, confidence: float) -> None:
        """Display a small intent badge below the customer message."""
        pct = int(confidence * 100)
        intent_display = intent.replace("_", " ")
        console.print(
            f"  [dim]  ↳ Intent: [italic]{intent_display}[/italic]  •  {pct}%[/dim]"
        )

    def show_escalation_notice(self, reason: str) -> None:
        """Single-line escalation alert (used in replay mode)."""
        console.print(f"\n  [bold red][⚠ ESCALATED][/bold red]  {reason}\n")

    # ── Dividers ──────────────────────────────────────────────────────────────

    def show_divider(self) -> None:
        console.print(Rule(style="dim blue"))

    # ── Session Summary Panel ─────────────────────────────────────────────────

    def show_session_summary(self, state: dict, log_path: str = "") -> None:
        """Render the end-of-session summary panel."""
        summary = state.get("session_summary") or {}
        lead = state.get("lead_data", {})
        gaps = state.get("sop_gaps", [])

        table = Table.grid(padding=(0, 2))
        table.add_column(style="dim", justify="right", min_width=16)
        table.add_column()

        # Intent
        intent_str = summary.get("customer_intent") or state.get("intent", "—")
        table.add_row("Intent:", f"[cyan]{intent_str}[/cyan]")

        # Lead score
        score = lead.get("qualification_score") or summary.get("qualification_score", "—")
        score_color = {"high": "green", "medium": "yellow", "low": "red"}.get(
            (score or "").lower(), "white"
        )
        table.add_row("Lead Score:", f"[{score_color}]{(score or '—').upper()}[/{score_color}]")

        # Escalation
        escalated = state.get("escalation_triggered", False)
        esc_str = "[bold red]YES[/bold red]" if escalated else "[green]No[/green]"
        table.add_row("Escalated:", esc_str)

        # SOP Gaps
        gap_str = f"[yellow]{len(gaps)} identified (logged)[/yellow]" if gaps else "[green]None[/green]"
        table.add_row("SOP Gaps:", gap_str)

        # Recommended next action
        action = summary.get("recommended_next_action", "—")
        table.add_row("Next Step:", f"[white]{action}[/white]")

        # Sentiment
        arc = summary.get("sentiment_arc") or " → ".join(state.get("sentiment_arc", []))
        if arc:
            table.add_row("Sentiment Arc:", f"[dim]{arc}[/dim]")

        # Log path
        if log_path:
            table.add_row("Log saved:", f"[dim]{log_path}[/dim]")

        console.print(
            Panel(
                table,
                title="[bold white]Session Summary[/bold white]",
                border_style="bright_blue",
                padding=(1, 2),
            )
        )
        console.print()
