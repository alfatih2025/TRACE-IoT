# Installation

Requires Python 3.11+. From a checkout, create and activate a virtual environment and run `python -m pip install -e .`. This installs the `trace-iot` command. PyYAML is the only core runtime dependency. The optional `mcp` extra is reserved for a future MCP server and currently does not provide MCP commands.

Run `trace-iot --help` for the stable CLI. For project skill installation, run `trace-iot install-skill codex|copilot|claude --project PATH`.
