"""
ui/typing_effect.py — Closira AI Workflow
Simulates an AI typing animation before printing a response.
Uses raw sys.stdout for character-by-character output (bypasses Rich buffering).
"""

from __future__ import annotations

import sys
import time

import config


def type_response(text: str, delay: float | None = None) -> None:
    """
    Print *text* character by character with a preceding "Aria is typing…" indicator.

    Parameters
    ----------
    text  : the full response string to type out
    delay : seconds between characters (defaults to config.TYPING_DELAY)
    """
    effective_delay = delay if delay is not None else config.TYPING_DELAY

    # Show typing indicator
    sys.stdout.write("\n  \033[2m● Aria is typing…\033[0m")
    sys.stdout.flush()
    time.sleep(0.65)

    # Erase the indicator line
    sys.stdout.write("\r" + " " * 40 + "\r")
    sys.stdout.flush()

    # Print the role label in green
    sys.stdout.write("\n  \033[1;32m[ARIA]\033[0m  ")
    sys.stdout.flush()

    if config.TYPING_ENABLED and effective_delay > 0:
        for char in text:
            sys.stdout.write(char)
            sys.stdout.flush()
            time.sleep(effective_delay)
    else:
        sys.stdout.write(text)
        sys.stdout.flush()

    sys.stdout.write("\n")
    sys.stdout.flush()
