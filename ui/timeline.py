"""
ui/timeline.py — Closira AI Workflow
Renders an end-of-session conversation stage timeline using Rich.
"""

from __future__ import annotations

from rich.console import Console
from rich.rule import Rule
from rich.text import Text

console = Console()

# All possible stages in display order
STAGE_DEFINITIONS = [
    ("intent_routing",      "Intent Detection"),
    ("faq_answering",       "FAQ Answered"),
    ("lead_qualification",  "Lead Qualified"),
    ("escalation",          "Escalation"),
    ("summary",             "Summary Generated"),
]


class Timeline:
    """Renders a visual stage-by-stage conversation timeline."""

    def render(self, state: dict) -> None:
        """
        Print the conversation timeline to the terminal.

        Parameters
        ----------
        state : full session state dict
        """
        completed = set(state.get("stages_completed", []))
        escalated = state.get("escalation_triggered", False)
        session_id = state.get("session_id", "session")
        lead_data = state.get("lead_data", {})
        intent = state.get("intent", "unknown")
        intent_conf = state.get("intent_confidence", 0.0)

        console.print()
        console.print(Rule("[bold cyan]Conversation Timeline[/bold cyan]", style="cyan"))
        console.print()

        for stage_key, stage_label in STAGE_DEFINITIONS:
            done = stage_key in completed

            # Special case: escalation display
            if stage_key == "escalation":
                if escalated:
                    icon = "⚠"
                    reason = state.get("escalation_reason", "Triggered")
                    detail = f"[bold red]{reason[:60]}[/bold red]"
                    label_style = "bold red"
                    icon_style = "bold red"
                else:
                    icon = "─"
                    detail = "[dim]Not triggered[/dim]"
                    label_style = "dim"
                    icon_style = "dim"
            elif done:
                icon = "✓"
                label_style = "bold green"
                icon_style = "green"

                # Add detail text per stage
                if stage_key == "intent_routing":
                    detail = (
                        f"[cyan]{intent}[/cyan] "
                        f"[dim]({int((intent_conf or 0) * 100)}%)[/dim]"
                    )
                elif stage_key == "faq_answering":
                    gap_count = len(state.get("sop_gaps", []))
                    detail = (
                        f"[green]{state['faq_count']} exchange(s)[/green]"
                        + (f"  [yellow]{gap_count} SOP gap(s) logged[/yellow]" if gap_count else "")
                    )
                elif stage_key == "lead_qualification":
                    svc = lead_data.get("service_interest", "—")
                    score = lead_data.get("qualification_score", "—")
                    detail = f"[green]{svc}[/green]  Score: [bold]{score or '—'}[/bold]"
                elif stage_key == "summary":
                    detail = f"[green]Saved to logs/{session_id}.json[/green]"
                else:
                    detail = ""
            else:
                icon = "○"
                label_style = "dim"
                icon_style = "dim"
                detail = "[dim]Skipped[/dim]"

            row = Text()
            row.append(f"  {icon}  ", style=icon_style)
            row.append(f"{stage_label:<26}", style=label_style)
            row.append_text(Text.from_markup(detail))
            console.print(row)

        console.print()
        console.print(Rule(style="cyan"))
        console.print()
