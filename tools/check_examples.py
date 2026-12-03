#!/usr/bin/env python3
"""The skills' examples follow the skills' own rules (owner, 2026-12-03: a rule changed and its examples did not).

Every YAML example in a web or mobile skill (found by a Markdown parser: a fence labelled yaml or yml in any case, and any other fence, indented code block or inline code span that parses as test steps) is PARSED (any YAML shape: block, inline `{action: CLICK, selector: x}`,
nested), then:
- every `selector`, `expectedText` and `expected` of every step is exactly one {{reference}} to a property the same
  file shows (an example under a "❌ **Wrong**" heading is exempt: it shows what not to do);
- every other {{reference}} is a property shown, a built-in (login, host, flow input) or a value the example captures;
- every property value shown in a `set_application_property(..., value='...')` call (read by Python's own parser, so each call's own arguments) is valid JSON;
- every example is valid YAML.
Exit 1 and name each problem. Needs PyYAML (tools/requirements.txt). Run: python3 tools/check_examples.py
"""
import ast, json, re, sys
from pathlib import Path

try:
    import yaml
    from markdown_it import MarkdownIt
except ImportError:
    sys.exit("check_examples needs PyYAML and markdown-it-py: pip install -r tools/requirements.txt")

SKILLS = Path(__file__).resolve().parent.parent / "plugins" / "proofarc-skills" / "skills"
UI_SKILLS = ("crawl-to-tests", "mobile-test", "reusable-flows", "create-test", "run-test")
# the fields the platform's web and mobile validators read as a locator or an expected text (UiTestService,
# MobileTestService), checked 2026-12-03; a `locator` map holds one locator per strategy
LOCATOR_KEYS = ("selector", "css", "cssSelector", "xpath", "element",
                "expected", "expectedText", "expectedValue")
LOCATOR_MAPS = ("locator",)
BUILT_IN = re.compile(r"^(username|password|baseUrl|input\.\w+)$")   # the run's login and host, and a flow's inputs
ONE_REF = re.compile(r"\{\{(\w+(?:\.\w+)*)\}\}")   # a name, or dotted names; never an empty part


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
    `have` is the set of property names that exist (shown in the file, or read and saved in an agent session)."""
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
            elif "." not in m.group(1) or m.group(1) not in (have or set()):
                out.append((k, v, "is not a known property (none shown or read has that name)"))
    return out


def _markdown(text):
    """The file's tokens from a real Markdown parser: every fence (``` or ~~~) and every inline code span."""
    return MarkdownIt().parse(text)


def blocks(text):
    """Every example that is YAML test steps: a fence labelled yaml or yml (any case), and any other code the Markdown
    parser finds (an unlabelled fence, an indented code block, an inline code span) that parses as test steps."""
    lines = text.split("\n")
    def holds_steps(body):
        try:
            return any(True for _ in steps_of(yaml.safe_load(body)))
        except yaml.YAMLError:
            return False
    def wrong_before(start):
        before = "\n".join(lines[max(0, start - 8):start])
        return "❌" in before.split("\n\n")[-1]
    for tok in _markdown(text):
        start = tok.map[0] if tok.map else 0
        if tok.type == "fence":
            label = (tok.info or "").strip().split()[0].lower() if (tok.info or "").strip() else ""
            if label in ("yaml", "yml") or (label == "" and holds_steps(tok.content)):
                yield tok.content, wrong_before(start), start + 1
        elif tok.type == "code_block" and holds_steps(tok.content):
            yield tok.content, wrong_before(start), start + 1
        elif tok.type == "inline":
            for child in tok.children or []:
                if child.type == "code_inline" and holds_steps(child.content):
                    yield child.content, wrong_before(start), start + 1


def _code_spans(text):
    """(line, code) for every fence body and inline code span."""
    for tok in _markdown(text):
        line = (tok.map[0] + 1) if tok.map else 1
        if tok.type == "fence":
            yield line, tok.content
        elif tok.type == "inline":
            for child in tok.children or []:
                if child.type == "code_inline":
                    yield line, child.content


def property_calls(text):
    """(line, key, value) for each set_application_property call, read by Python's own parser, so a call's
    arguments are exactly that call's, however it is laid out. key or value is None when it is not a plain string."""
    for line, code in _code_spans(text):
        if "set_application_property(" not in code:
            continue
        src = code.strip()
        try:
            tree = ast.parse(src)
        except SyntaxError:
            yield line, None, None
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "id", getattr(node.func, "attr", None)) == "set_application_property":
                kw = {k.arg: k.value for k in node.keywords}
                def as_written(n):
                    # the text between the quotes exactly as the example shows it: an agent reads the example
                    # literally, so `\"` stays `\"` (Python would decode it); Python only finds where it begins and ends
                    if not (isinstance(n, ast.Constant) and isinstance(n.value, str)):
                        return None
                    seg = ast.get_source_segment(src, n) or ""
                    return seg[1:-1] if len(seg) >= 2 and seg[0] == seg[-1] and seg[0] in "'\"" else None
                yield line, as_written(kw.get("key")), as_written(kw.get("value"))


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
