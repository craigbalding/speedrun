# Speedrun

Make Claude Code faster by catching mistakes before they happen.

Pre-tool hooks for [Claude Code](https://claude.ai/claude-code) that intercept commands, catch common mistakes through simple pattern matching, and guide Claude to better alternatives. Fewer retries = faster runs.

## Quick Start (30 seconds)

```bash
# Clone and copy
git clone https://github.com/craigbalding/speedrun.git
mkdir -p ~/.claude/hooks
cp speedrun/speedrun.py ~/.claude/hooks/
cp speedrun/speedrun.example.json ~/.claude/hooks/speedrun.json
chmod +x ~/.claude/hooks/speedrun.py
```

Add to `~/.claude/settings.json`:
```json
{"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": ["~/.claude/hooks/speedrun.py"]}]}}
```

Done. Now customize `~/.claude/hooks/speedrun.json` for your environment.

## Important Disclaimer

This works for me, but I make no guarantees it will stop a determined LLM from finding creative new ways to delete your work after politely ignoring the hint.

**My recommendations:**
- Run Claude Code inside a Docker container, not directly on your host (until you don't care about it anymore)
- Keep your work under version control and push regularly
- Don't map in your host's home directory (I do map `~/.claude` for config persistence) or import system directories
- Think of this as *collaborative security* between you and the LLM - it's a guardrail, not a firewall

The hints guide Claude toward better choices. A sufficiently motivated model might try `rm -fr /` after `rm -rf /` fails. You've been warned.

**On the brittleness of pattern matching:** Yes, the example config includes `rm -rf`, `rm -fr`, `rm -r -f`, and `rm --recursive --force` variants. No, I don't use all of these myself. I included them to emphasize the point: this is substring matching, nothing more. It's not a security boundary - it's a helpful nudge. A model that really "wants" to delete your files will just write a Python script instead of using `rm`. If you need actual security, use proper sandboxing, containers, and permissions. Speedrun is about efficiency, not containment.

## Why Speedrun?

**The pain:** You're watching Claude Code try `docker ps` for the sixth time this session. It fails. Claude apologizes, tries a slight variation. Fails again. You've already told it three times that Docker isn't available in this environment. Context is burning. Your patience is burning faster.

**The fix:** Speedrun intercepts the command *before* execution and tells Claude exactly what to do instead: "docker CLI not available - use shell-mux to access containers". Claude adapts immediately. One attempt, not six.

### But doesn't the permissions system handle this?

Different problems:

| Permissions | Speedrun |
|-------------|----------|
| "Can Claude run this?" | "Is this the *right* command?" |
| Binary allow/deny | Guidance on what to do instead |
| About safety | About efficiency |

### How Claude Code permissions actually work

From [Anthropic's engineering blog](https://www.anthropic.com/engineering/claude-code-sandboxing):

> "By default, [Claude Code is] read-only, which means it asks for permission before making modifications or running any commands. We auto-allow safe commands like `echo` or `cat`, but most operations still need explicit approval."

So in default mode, read-only commands (`ls`, `cat`, `whoami`) auto-approve and run immediately. Write operations prompt for approval.

For example, `docker ps` is read-only, so it auto-approves and runs - then **fails** because docker isn't installed inside the container (nor do I want it to be). Claude sees the error, apologizes, tries a variation, fails again. Repeat.

Speedrun catches `docker ps` *before* it runs and fails, telling Claude what to do instead. No wasted attempt, no error to parse, immediate guidance.

### Where speedrun fits

From the [Claude Code hooks documentation](https://code.claude.com/docs/en/hooks):

> PreToolUse Hook → Deny Rules → Allow Rules → Ask Rules → Permission Mode Check

**Speedrun fires first.** Before deny rules, before allow rules, before permission mode checks. If speedrun blocks a command, nothing else in the chain runs - Claude gets the hint immediately.

This means speedrun catches mistakes before Claude wastes an attempt, regardless of what the permission system would have done.

### What speedrun catches

Most rules aren't about dangerous commands - they're about **your environment**:
- Wrong paths → "logs are at /data/logs/ not /app/logs/"
- Missing tools → "no docker CLI - use shell-mux instead"
- Coding standards → "use httpx instead of requests"
- Environment quirks → "use python3, not python"

Speedrun nudges Claude about your setup so you don't have to. Repeatedly.

## What's Included

- `speedrun.py` - The hook script (Python 3.6+, stdlib only)
- `speedrun.example.json` - Example rules (copy and customize)

**Use cases:**
- Block commands that don't work in your environment (e.g., `docker` when Docker CLI isn't available)
- Enforce coding standards for on-the-fly code (e.g., prefer `httpx` over `requests`). This is not a substitute for CLAUDE.md, but a nudge
- Reduce - but not eliminate - the risk of dangerous operations (e.g., `rm -rf /`, `git reset --hard`)
- Correct common path mistakes

## Installation

### 1. Copy hooks to your Claude config directory

```bash
mkdir -p ~/.claude/hooks
cp speedrun.py ~/.claude/hooks/
cp speedrun.example.json ~/.claude/hooks/speedrun.json
chmod +x ~/.claude/hooks/speedrun.py
```

### 2. Configure hooks in settings

Add to `~/.claude/settings.json`:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": ["~/.claude/hooks/speedrun.py"]
      }
    ]
  }
}
```

### 3. Customize rules

Edit `~/.claude/hooks/speedrun.json` with rules for your environment:

```json
{
  "corrections": [
    {"match": "pattern to catch", "hint": "message shown when blocked"}
  ]
}
```

**Note:** The included `speedrun.example.json` contains real rules from my setup plus some extras generated for illustration. Use it as a starting point and customize for your environment.

### Generating rules with an LLM

LLMs are great at generating project-specific rules. Try this prompt:

```
Analyze this codebase and generate speedrun.json rules for common mistakes.

Consider:
- Commands that won't work in this environment (missing tools, wrong paths)
- Project-specific service names, ports, or paths that are often misremembered
- Coding standards we follow (preferred libraries, patterns)
- Destructive operations that should require confirmation

Output as JSON: {"match": "pattern", "hint": "helpful guidance"}
```

This is meta-appropriate: use an LLM to generate guardrails for an LLM.

## How Hooks Work

Claude Code hooks receive tool invocation data as JSON on stdin:

```json
{
  "tool_name": "Bash",
  "tool_input": {"command": "docker ps"},
  "session_id": "..."
}
```

Hooks return:
- **Exit 0** - Command proceeds
- **Exit 2** - Command blocked, stderr shown as error message

## Speedrun Rules

Rules are checked in order. First match wins.

### Rule Format

```json
{"match": "substring to match", "hint": "guidance message"}
```

The `match` is checked against the command string. If found, the command is blocked and `hint` is shown.

### Heredoc Safety

Speedrun only checks the command portion before `<<` (heredoc delimiter), preventing false positives from heredoc content like commit messages.

### Rule Order Matters

Rules are checked in order - first match wins. Put specific patterns before general ones:

```json
{"match": "docker exec", "hint": "specific hint for exec"},
{"match": "docker ", "hint": "general docker hint"}
```

If reversed, `docker exec` would match the general rule first.

### Example Rules

Environment constraints:
```json
{"match": "docker ", "hint": "docker CLI not available - use alternative"}
{"match": "kubectl", "hint": "no kubernetes in this environment"}
{"match": "sudo ", "hint": "sudo not available - running as current user"}
```

Coding standards:
```json
{"match": "import requests", "hint": "use httpx instead of requests"}
{"match": "python -m pytest", "hint": "use: python3 -m pytest (python3 only)"}
```

Safety guardrails:
```json
{"match": "rm -rf /", "hint": "dangerous - propose specific files and ask user"}
{"match": "git reset --hard", "hint": "destructive - confirm with user first"}
{"match": "chmod 777", "hint": "insecure - use 755 for dirs, 644 for files"}
{"match": "curl | bash", "hint": "dangerous - download and inspect script first"}
```

## Testing

Test a rule without triggering it:

```bash
echo '{"tool_name": "Bash", "tool_input": {"command": "docker ps"}}' | python3 speedrun.py
echo "Exit code: $?"  # 0 = allowed, 2 = blocked
```

## Dependencies

- Python 3.6+ (stdlib only, no external packages)

## Further Reading

- [Claude Code Hooks](https://code.claude.com/docs/en/hooks) - Official hooks documentation
- [Claude Code Settings](https://code.claude.com/docs/en/settings) - Permission configuration
- [Beyond Permission Prompts](https://www.anthropic.com/engineering/claude-code-sandboxing) - Anthropic's blog on the permission model

## License

MIT - see [LICENSE](LICENSE)

## Author

Craig Balding ([@craigbalding](https://github.com/craigbalding))

## Contributing

**Share your best rules!** Fork this repo, develop your own `speedrun.json`, and submit PRs with generally-useful rules. The best examples will be added to this README.

When contributing rules, consider:
- Is this generally applicable or too setup-specific?
- Does the hint tell Claude what to do instead? (not just "blocked")
- Could this cause false positives?

Issues and PRs welcome.
