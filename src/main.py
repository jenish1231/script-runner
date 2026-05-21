"""
TUI Script Runner
-----------------
Reads a JSON file of scripts and lets you fuzzy-search, select, and run them
interactively.

JSON schema:
  [
    {
      "name":        "Display name",
      "description": "What it does",
      "exec":        "command or /path/to/script"
    },
    ...
  ]

Usage:
  python run.py [scripts.json]
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import Footer, Header, Input, Label, ListItem, ListView


# ──────────────────────────────────────────────────────────────────────────────
# Widget: one row in the script list
# ──────────────────────────────────────────────────────────────────────────────


class ScriptItem(ListItem):
    """A list item that carries the original script dict."""

    def __init__(self, script: dict) -> None:
        self.script = script
        name = script.get("name", "Unnamed")
        desc = script.get("description", "")
        cmd = script.get("exec", "")
        super().__init__(
            Label(f"[bold cyan]{name}[/bold cyan]  [dim]{desc}[/dim]"),
            Label(f"  [italic dim]▸ {cmd}[/italic dim]", markup=True),
        )


# ──────────────────────────────────────────────────────────────────────────────
# App
# ──────────────────────────────────────────────────────────────────────────────


class ScriptRunner(App):
    """Searchable TUI for picking and launching a script."""

    CSS = """
    Screen {
        background: $surface;
    }

    Header {
        background: $primary-darken-2;
    }

    #search {
        margin: 1 1 0 1;
        border: tall $primary;
    }

    #script-list {
        margin: 0 1;
        height: 1fr;
        border: round $primary-darken-1;
        scrollbar-color: $primary;
    }

    ScriptItem {
        padding: 0 1;
        height: 2;
    }

    ScriptItem:hover {
        background: $primary-darken-2;
    }

    ScriptItem.--highlight {
        background: $accent-darken-1;
    }

    #status {
        margin: 0 1;
        padding: 0 1;
        height: 1;
        color: $text-muted;
    }

    #no-results {
        margin: 2 1;
        color: $text-muted;
        text-align: center;
    }
    """

    BINDINGS = [
        Binding("escape", "quit", "Quit", show=True),
        Binding("enter", "run_selected", "Run", show=True),
        Binding("ctrl+c", "quit", "Quit", show=False),
        Binding("down", "focus_list", "↓ List", show=False),
        Binding("ctrl+j", "focus_list", "Focus list", show=False),
    ]

    def __init__(self, scripts: list[dict], **kwargs) -> None:
        super().__init__(**kwargs)
        self.all_scripts = scripts
        self.filtered = list(scripts)
        self.selected: Optional[dict] = None

    # ── layout ─────────────────────────────────────────────────────────────

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Input(
            placeholder="  Search by name, description, or command…", id="search"
        )
        yield ListView(id="script-list")
        yield Label(id="status")
        yield Footer()

    def on_mount(self) -> None:
        self._refresh_list(self.all_scripts)
        self.query_one("#search", Input).focus()

    # ── helpers ─────────────────────────────────────────────────────────────

    def _refresh_list(self, scripts: list[dict]) -> None:
        lv = self.query_one("#script-list", ListView)
        lv.clear()
        for s in scripts:
            lv.append(ScriptItem(s))
        total = len(self.all_scripts)
        shown = len(scripts)
        self.query_one("#status", Label).update(
            f"[dim]{shown}/{total} scripts  •  ↑↓ navigate  •  Enter run  •  Esc quit[/dim]"
        )

    # ── events ──────────────────────────────────────────────────────────────

    def on_input_changed(self, event: Input.Changed) -> None:
        q = event.value.lower().strip()
        self.filtered = (
            [
                s
                for s in self.all_scripts
                if q in s.get("name", "").lower()
                or q in s.get("description", "").lower()
                or q in s.get("exec", "").lower()
            ]
            if q
            else list(self.all_scripts)
        )
        self._refresh_list(self.filtered)
        # keep list index in bounds
        lv = self.query_one("#script-list", ListView)
        if self.filtered:
            lv.index = 0

    def on_input_submitted(self, _: Input.Submitted) -> None:
        """Enter in search box → move focus to list and run the first item."""
        lv = self.query_one("#script-list", ListView)
        if self.filtered:
            lv.focus()
            lv.index = 0
            self._execute_at(0)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        lv = self.query_one("#script-list", ListView)
        self._execute_at(lv.index)

    # ── actions ─────────────────────────────────────────────────────────────

    def action_run_selected(self) -> None:
        lv = self.query_one("#script-list", ListView)
        if lv.has_focus and lv.index is not None:
            self._execute_at(lv.index)

    def action_focus_list(self) -> None:
        self.query_one("#script-list", ListView).focus()

    # ── internal ────────────────────────────────────────────────────────────

    def _execute_at(self, index: int) -> None:
        if 0 <= index < len(self.filtered):
            self.selected = self.filtered[index]
            self.exit()


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────


def load_scripts(path: str) -> list[dict]:
    p = Path(path)

    if not p.exists():
        sys.exit(
            f"Error: '{p}' not found.\nHint: place your scripts.json at ~/.config/script-runner/scripts.json or pass a path explicitly."
        )
    with p.open() as fh:
        data = json.load(fh)
    if not isinstance(data, list):
        sys.exit("Error: JSON file must be a list of objects.")
    required = {"name", "exec"}
    for i, item in enumerate(data):
        missing = required - item.keys()
        if missing:
            sys.exit(f"Error: item #{i} is missing field(s): {', '.join(missing)}")
    return data


def run_command(script: dict) -> None:
    cmd = script["exec"]
    name = script.get("name", cmd)
    sep = "─" * 60
    print(f"\n{sep}")
    print(f"  ▸ {name}")
    print(f"  {cmd}")
    print(f"{sep}\n")

    # Replace the current process with the command so it gets a true
    # interactive terminal (insert mode).  Fall back to subprocess for
    # compound shell expressions (pipes, &&, etc.).
    parts = cmd.split()
    if len(parts) == 1 and not any(c in cmd for c in ("|", "&", ";", "$", ">")):
        executable = parts[0]
        if os.path.isabs(executable) or "/" in executable:
            os.execv(executable, parts)
        else:
            os.execvp(executable, parts)
    else:
        subprocess.run(cmd, shell=True)


# ──────────────────────────────────────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────────────────────────────────────


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(
        description="TUI Script Runner – search and execute scripts from a JSON file",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "file",
        nargs="?",
        default=str(Path.home() / ".config" / "script-runner" / "scripts.json"),
        help="Path to the JSON scripts file (default: ~/.config/script-runner/scripts.json)",
    )
    args = parser.parse_args()

    scripts = load_scripts(args.file)
    if not scripts:
        sys.exit("No scripts found.")

    app = ScriptRunner(scripts)
    app.run()

    if app.selected:
        run_command(app.selected)


if __name__ == "__main__":
    main()
