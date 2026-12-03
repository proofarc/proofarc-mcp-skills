#!/usr/bin/env python3
"""The skills' examples follow the skills' own rules (owner, 2026-12-03: a rule changed and its examples did not).

Every YAML example in a web or mobile skill (fenced yaml or yml in any case, or unlabelled holding steps) is PARSED (any YAML shape: block, inline `{action: CLICK, selector: x}`,
nested), then:
- every `selector`, `expectedText` and `expected` of every step is exactly one {{reference}} to a property the same
  file shows (an example under a "❌ **Wrong**" heading is exempt: it shows what not to do);
- every other {{reference}} is a property shown, a built-in (login, host, flow input) or a value the example captures;
- every property value shown in a `set_application_property(..., value='...')` call, on one line or several, is valid JSON;
- every example is valid YAML.
Exit 1 and name each problem. Needs PyYAML (tools/requirements.txt). Run: python3 tools/check_examples.py
"""
import json, re, sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("check_examples needs PyYAML: pip install -r tools/requirements.txt")

SKILLS = Path(__file__).resolve().parent.parent / "plugins" / "proofarc-skills" / "skills"
UI_SKILLS = ("crawl-to-tests", "mobile-test", "reusable-flows", "create-test", "run-test")
# the fields the platform's web and mobile validators read as a locator or an expected text (UiTestService,
# MobileTestService), checked 2026-12-03; a `locator` map holds one locator per strategy
LOCATOR_KEYS = ("selector", "css", "cssSelector", "xpath", "element",
                "expected", "expectedText", "expectedValue")
LOCATOR_MAPS = ("locator",)
BUILT_IN = re.compile(r"^(username|password|baseUrl|input\.\w+)$")   # the run's login and host, and a flow's inputs
ONE_REF = re.compile(r"\{\{([\w.]+)\}\}")


def steps_of(node):
    """Every mapping with an `action`, wherever it sits in the document."""
    if isinstance(node, dict):
        if "action" in node:
            yield node
        for v in node.values():
            yield from steps_of(v)
    elif isinstance(node, list):
        for v in node:
            yield from steps_of(v)


def strings_of(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for v in node.values():
            yield from strings_of(v)
    elif isinstance(node, list):
        for v in node:
            yield from strings_of(v)


def captured_of(doc):
    names = set()
    for st in steps_of(doc):
        for k in ("variable", "variableName"):
            if isinstance(st.get(k), str):
                names.add(st[k])
    if isinstance(doc, dict) and isinstance(doc.get("outputs"), list):
        names |= {o for o in doc["outputs"] if isinstance(o, str)}
    return names


def locator_problems(doc, have=None):
    """(key, value, why) for each selector or expected text that is not one reference to a known property.
    `have` None means any property reference will do (used where the property list is not known)."""
    out = []
    for st in steps_of(doc):
        pairs = [(k, st[k]) for k in LOCATOR_KEYS if k in st]
        for mk in LOCATOR_MAPS:
            if isinstance(st.get(mk), dict):
                pairs += [(f"{mk}.{k}", v) for k, v in st[mk].items()]
            elif mk in st:
                pairs.append((mk, st[mk]))
        for k, v in pairs:
            m = ONE_REF.fullmatch(v.strip()) if isinstance(v, str) else None
            if not m:
                out.append((k, v, "is a literal; write a property reference"))
            elif "." not in m.group(1) or (have is not None and m.group(1) not in have):
                out.append((k, v, "is not a property this file shows"))
    return out


def blocks(text):
    """Every fenced example that is YAML: labelled yaml or yml (any case), or unlabelled and holding test steps."""
    for m in re.finditer(r"```[ \t]*([A-Za-z0-9_+-]*)[^\n]*\n(.*?)```", text, re.S):
        label, body = m.group(1).lower(), m.group(2)
        if label not in ("yaml", "yml", ""):
            continue
        if label == "":
            try:
                if not any(True for _ in steps_of(yaml.safe_load(body))):
                    continue
            except yaml.YAMLError:
                continue
        before = text[max(0, m.start() - 200):m.start()]
        yield body, "❌" in before.split("\n\n")[-1], text[:m.start()].count("\n") + 1


CALL = re.compile(r"set_application_property\(")
VALUE = re.compile(r"""value\s*=\s*'((?:\\.|[^'\\])*)'""", re.S)
KEY = re.compile(r"""key\s*=\s*["'](\w+)["']""")


def property_calls(text):
    """(line, key, value text) for each set_application_property call, on one line or several."""
    starts = [m.start() for m in CALL.finditer(text)]
    for n, i in enumerate(starts):
        span = text[i:starts[n + 1] if n + 1 < len(starts) else len(text)]
        v, k = VALUE.search(span), KEY.search(span)
        yield text[:i].count("\n") + 1, (k.group(1) if k else None), (v.group(1).replace("\\'", "'") if v else None)


def held(text):
    out = set()
    def walk(prefix, node):
        for k, v in node.items():
            if isinstance(v, dict):
                walk(f"{prefix}.{k}", v)
            else:
                out.add(f"{prefix}.{k}")
    for _line, key, value in property_calls(text):
        try:
            data = json.loads(value) if key and value else None
        except ValueError:
            data = None
        if isinstance(data, dict):
            walk(key, data)
    for m in re.finditer(r"`(\w+(?:\.\w+)*)` holds `(\{.*?\})`", text):
        try:
            walk(m.group(1), json.loads(m.group(2)))
        except ValueError:
            pass
    return out


def problems():
    found = []
    for skill in UI_SKILLS:
        for f in sorted((SKILLS / skill).glob("*.md")):
            text = f.read_text()
            name = f"{skill}/{f.name}"
            for line, key, value in property_calls(text):
                if key is None or value is None:
                    found.append(f"{name}:{line}: a set_application_property call whose key or value this check cannot read")
                    continue
                try:
                    json.loads(value)
                except ValueError as e:
                    found.append(f"{name}:{line}: property value is not valid JSON ({e})")
            have = held(text)
            for body, wrong, line in blocks(text):
                if wrong:
                    continue
                try:
                    doc = yaml.safe_load(body)
                except yaml.YAMLError as e:
                    found.append(f"{name}:{line}: the example is not valid YAML ({str(e).splitlines()[0]})")
                    continue
                for k, v, why in locator_problems(doc, have):
                    found.append(f"{name}:{line}: {k} {v!r} {why}")
                captured = captured_of(doc)
                for s in strings_of(doc):
                    for ref in ONE_REF.findall(s):
                        if not (BUILT_IN.match(ref) or ref in have or ref in captured):
                            found.append(f"{name}:{line}: {{{{{ref}}}}} is neither a property this file shows, a built-in nor a captured value")
    return sorted(set(found))


if __name__ == "__main__":
    p = problems()
    for x in p:
        print(x)
    print(f"{len(p)} problem(s)" if p else "examples follow the rules")
    sys.exit(1 if p else 0)
