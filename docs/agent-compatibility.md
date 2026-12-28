# Agent compatibility

The canonical portable Agent Skill lives at `skills/trace-iot/`. `trace-iot install-skill HOST` copies it into `.agents/skills/trace-iot/` (Codex), `.github/skills/trace-iot/` (Copilot), or `.claude/skills/trace-iot/` (Claude Code) beneath the selected project directory. The installer does not install or configure an agent host.

Discovery is host/version dependent. CLI execution requires the host to have shell access, Python environment access, and permission to read the project evidence. This repository has not yet established a tested host-version matrix. MCP integration is not implemented in this MVP.
