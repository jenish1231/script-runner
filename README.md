# Script Runner

A terminal UI for searching and executing scripts defined in a JSON file.

## Preview

```
┌──────────────────────────────────────────────────────────┐
│  Script Runner                              10:33:10      │
├──────────────────────────────────────────────────────────┤
│  🔍 Search by name, description, or command…             │
├──────────────────────────────────────────────────────────┤
│  Python REPL      Open an interactive Python shell       │
│  ▸ python3                                               │
│ ▶ Bash Shell      Open a new interactive bash session    │
│  ▸ bash                                                  │
│  HTTP Server      Serve current directory on port 8080   │
│  ▸ python3 -m http.server 8080                           │
├──────────────────────────────────────────────────────────┤
│  10/10 scripts  •  ↑↓ navigate  •  Enter run  •  Esc quit│
└──────────────────────────────────────────────────────────┘
```

## Installation

From the project directory, install it as a `uv` tool:

```bash
uv tool install .
```

This installs `scripts` as a standalone command available system-wide — no PATH changes or symlinks required.

---

## Usage

```
scripts [path/to/scripts.json]
```

If no file is provided, it defaults to `~/.config/script-runner/scripts.json`.

| Key | Action |
|-----|--------|
| Type anything | Filter scripts by name, description, or command |
| `↑` / `↓` | Navigate the list |
| `↓` or `Ctrl+J` | Move focus from the search box to the list |
| `Enter` (in search) | Run the first matching script immediately |
| `Enter` (in list) | Run the selected script |
| `Esc` / `Ctrl+C` | Quit without running |

---

## JSON format

```json
[
  {
    "name": "Start Dev Server",
    "description": "Start the local development server",
    "exec": "python3 -m http.server 8080"
  },
  {
    "name": "Bash Shell",
    "description": "Open a new interactive bash session",
    "exec": "bash"
  },
  {
    "name": "Deploy",
    "description": "Run the deployment script",
    "exec": "/home/user/scripts/deploy.sh"
  }
]
```

| Field | Required | Description |
|-------|----------|-------------|
| `name` | ✅ | Short display name |
| `description` | — | One-line description shown in the list |
| `exec` | ✅ | Shell command or absolute path to execute |

The `exec` field supports anything a shell can run:
- Simple commands: `ls -la`
- Compound expressions: `cd /tmp && ls`
- Absolute paths: `/usr/local/bin/mytool --flag`
- Scripts: `./scripts/build.sh`

---

## Requirements

- Python 3.9+
- [textual](https://github.com/Textualize/textual) ≥ 0.47
