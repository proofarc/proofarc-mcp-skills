#!/usr/bin/env python3
"""The skills' examples follow the skills' own rules (owner, 2026-12-03: a rule changed and its examples did not).

For every web and mobile skill file:
- every `selector:`, `expectedText:` and `expected:` in a YAML example is a {{reference}}, never a literal
  (an example under a "❌ **Wrong**" heading is exempt: it shows what not to do);
- every property value shown in a `set_application_property(..., value='...')` call is valid JSON;
- a `selector:` / expected-text reference is a property the same file shows (never a bare one-word name);
- any other reference is a property shown, a built-in (login, host, flow input) or a value captured in the same example.
Exit 1 and name each problem. Run: python3 tools/check_examples.py
"""
import json, re, sys
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / "plugins" / "proofarc-skills" / "skills"
UI_SKILLS = ("crawl-to-tests", "mobile-test", "reusable-flows", "create-test", "run-test")
LOCATOR_KEYS = ("selector", "expectedText", "expected")
BUILT_IN = re.compile(r"^(username|password|baseUrl|input\.\w+)$")   # the run's login and host, and a flow's inputs

def blocks(text):
    for m in re.finditer(r"```yaml\n(.*?)```", text, re.S):
        before = text[max(0, m.start() - 200):m.start()]
        yield m.group(1), "❌" in before.split("\n\n")[-1], text[:m.start()].count("\n") + 1

def held(text):
    out = set()
    for m in re.finditer(r"set_application_property\([^\n]*?key=\"(\w+)\", value='(\{.*?\})'\)", text):
        try:
            data = json.loads(m.group(2))
        except ValueError:
            continue
        def walk(prefix, node):
            for k, v in node.items():
                (walk if isinstance(v, dict) else lambda p, _v: out.add(p))(f"{prefix}.{k}", v)
        walk(m.group(1), data)
    for m in re.finditer(r"`(\w+(?:\.\w+)*)` holds `(\{.*?\})`", text):
        try:
            data = json.loads(m.group(2))
        except ValueError:
            continue
        out |= {f"{m.group(1)}.{k}" for k in data}
    return out

def problems():
    found = []
    for skill in UI_SKILLS:
        for f in sorted((SKILLS / skill).glob("*.md")):
            text = f.read_text()
            name = f"{skill}/{f.name}"
            for m in re.finditer(r"set_application_property\([^\n]*?value='(\{.*?\})'\)", text):
                try:
                    json.loads(m.group(1))
                except ValueError as e:
                    found.append(f"{name}:{text[:m.start()].count(chr(10)) + 1}: property value is not valid JSON ({e})")
            have = held(text)
            for body, wrong, line0 in blocks(text):
                if wrong:
                    continue
                captured = set(re.findall(r"(?:variable|variableName|outputs?):\s*\[?\s*['\"]?(\w+)", body))
                for i, line in enumerate(body.split("\n")):
                    m = re.match(r"\s*-?\s*(%s):\s*(.+?)\s*$" % "|".join(LOCATOR_KEYS), line)
                    if m:
                        ref = re.fullmatch(r"""["']?\{\{([\w.]+)\}\}["']?""", m.group(2))
                        if not ref:
                            found.append(f"{name}:{line0 + i + 1}: {m.group(1)} is a literal ({m.group(2)}); write a property reference")
                        elif ref.group(1) not in have:
                            found.append(f"{name}:{line0 + i + 1}: {m.group(1)} {{{{{ref.group(1)}}}}} is not a property this file shows")
                        continue
                    for ref in re.findall(r"\{\{([\w.]+)\}\}", line):
                        if not (BUILT_IN.match(ref) or ref in have or ref in captured):
                            found.append(f"{name}:{line0 + i + 1}: {{{{{ref}}}}} is neither a property this file shows, a built-in nor a captured value")
    return found

if __name__ == "__main__":
    p = problems()
    for x in p:
        print(x)
    print(f"{len(p)} problem(s)" if p else "examples follow the rules")
    sys.exit(1 if p else 0)
