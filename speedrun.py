#!/usr/bin/env python3
"""Speedrun hook - catch common mistakes and provide corrections."""
import json
import sys
from pathlib import Path

CONFIG = Path(__file__).parent / "speedrun.json"

try:
    input_data = json.load(sys.stdin)
except json.JSONDecodeError:
    sys.exit(0)

if input_data.get("tool_name") != "Bash":
    sys.exit(0)

command = input_data.get("tool_input", {}).get("command", "")
if not command:
    sys.exit(0)

# Only check command portion, not heredoc content
command = command.split("<<")[0]

try:
    config = json.loads(CONFIG.read_text())
except (json.JSONDecodeError, FileNotFoundError):
    sys.exit(0)

for rule in config.get("corrections", []):
    if rule["match"] in command:
        hint = rule.get("hint", config.get("default_hint", "blocked"))
        sys.stderr.write(hint)
        sys.exit(2)

sys.exit(0)
