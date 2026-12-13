#!/usr/bin/env python3
"""Every tool a skill names is one the ProofArc MCP server serves (skills#5, 2026-12-13).

api-test told the AI to call `validate_scenario_yaml` and `create_scenario_from_yaml` (renamed in October, #628) and
`create_scenario_from_swagger` (removed in December, #1168). Each call answers "renamed" or "removed" and runs
nothing, so the model loses a turn on every one. No check read the names.

A tool name in a skill is a snake_case word followed by `(` (`get_api_digest(app, ...)`), or the last part of an
`mcp__<server>__<tool>` name. Each must be in the server's own list, passed as a file with one name per line. Make the
list from the MCP server the skills ship against (the tspc-cloud-platform repo, its mcp-agent folder):

    cd mcp-agent && .venv/bin/python -c "import asyncio; from proofarc_mcp.config import Settings; \
from proofarc_mcp.server import build_for_http; s = Settings(url='http://x.invalid', username=None, password=None, \
http_host='0.0.0.0', http_port=8080, request_timeout_s=10, allowed_hosts=(), allowed_origins=()); \
print('\\n'.join(sorted(t.name for t in asyncio.run(build_for_http(s).mcp.list_tools()))))" > /tmp/tools.txt

Run: python3 tools/check_tool_names.py /tmp/tools.txt   (exit 1 names each unknown tool, with file and line)
"""
import re
import sys
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / "plugins" / "proofarc-skills" / "skills"
CALL = re.compile(r"(?<![\w.])([a-z][a-z0-9]*(?:_[a-z0-9]+)+)\(")
PREFIXED = re.compile(r"mcp__[\w<>-]+?__([a-z][a-z0-9_]*[a-z0-9])")
# snake_case words followed by "(" that are not tools: generators and placeholders the skills show on purpose
NOT_TOOLS = {"random_string", "random_int", "iso_timestamp"}


def problems(tools: set[str]) -> list[str]:
    out = []
    for f in sorted(SKILLS.rglob("*.md")):
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            for name in CALL.findall(line) + PREFIXED.findall(line):
                if name not in tools and name not in NOT_TOOLS:
                    out.append(f"{f.relative_to(SKILLS)}:{n}: `{name}` is not a tool the server serves")
    return out


def main() -> int:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    tools = {t.strip() for t in Path(sys.argv[1]).read_text().splitlines() if t.strip()}
    if len(tools) < 50 or "get_working_context" not in tools:
        sys.exit(f"{sys.argv[1]} does not look like the server's tool list ({len(tools)} names)")
    found = problems(tools)
    print("\n".join(found) if found else f"every tool named in the skills is served ({len(tools)} tools)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
