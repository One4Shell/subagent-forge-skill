#!/usr/bin/env python3
"""validate.py — lint pi-subagents agent definitions.

Checks the frontmatter, enums, tool allowlist, discovery path and referenced
helper scripts of one or more agent Markdown files. Exits non-zero when errors
are found.

Usage:
    python3 validate.py <path>            # agent .md file or legacy agent dir
    python3 validate.py --all <dir>       # every agent .md under <dir> (recursive)
    python3 validate.py --strict <path>   # warnings also fail
    python3 validate.py --json <path>     # machine-readable output
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

# Rules mirror pi-subagents 0.91.0 (src/agents/frontmatter.js, agents.js).
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
# Any path-like token containing scripts/, including scripts/<agent>/<file>.
SCRIPT_REF_RE = re.compile(r"(?<![A-Za-z0-9._/~-])((?:[A-Za-z0-9._~-]*/)*scripts/[A-Za-z0-9._/-]*[A-Za-z0-9_-])")

KNOWN_TOOLS = {
    "read", "grep", "find", "ls", "bash", "edit", "write",
    "subagent", "contact_supervisor", "watchdog_diff",
}
VALID_THINKING = {"off", "minimal", "low", "medium", "high", "xhigh", "max", "inherit", "false"}
VALID_PROMPT_MODE = {"replace", "append"}
VALID_CONTEXT = {"fresh", "fork"}
VALID_ACCEPTANCE = {"read-only", "writer"}
BOOL_FIELDS = ("async", "inheritProjectContext", "inheritGlobalContext", "inheritSkills", "defaultProgress")
PI_ONLY_FIELDS = (
    "tools", "excludeTools", "allowNestedSubagents", "allowedAgents", "model", "thinking",
    "extensions", "subagentOnlyExtensions", "mutationTools", "maxSubagentDepth", "skills",
    "skill", "skillPath", "toolBudget", "permission", "permissions",
)
DISCOVERY_MARKERS = (".pi/agents", ".pi/agent/agents", ".agents/")
PLACEHOLDER = "describe what this agent does"
SCRIPT_PLACEHOLDER = "TODO: implement the deterministic step"


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.notes: list[str] = []

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    def note(self, msg: str) -> None:
        self.notes.append(msg)

    @property
    def ok(self) -> bool:
        return not self.errors


def fold(lines: list[str]) -> str:
    out, blank = "", 0
    for line in lines:
        line = line.rstrip()
        if not line:
            blank += 1
            continue
        if out:
            out += "\n" * blank if blank else ("\n" if line[0] in " \t" else " ")
        out, blank = out + line, 0
    return out.strip()


def parse_frontmatter(text: str) -> tuple[dict[str, str] | None, str]:
    """Port of the pi-subagents parser. It is NOT a full YAML parser: values are
    strings, only the outer quotes are stripped and '' stays as two characters."""
    text = text.replace("\r\n", "\n")
    end = text.find("\n---", 3)
    if not text.startswith("---") or end == -1:
        return None, text
    data: dict[str, str] = {}
    key, style, indent, block = None, "", 0, []

    def flush() -> None:
        common = min((len(l) - len(l.lstrip()) for l in block if l.strip()), default=0)
        lines = [l[common:] for l in block]
        if style.startswith(">"):
            data[key] = fold(lines)
        else:
            data[key] = "\n".join(lines).strip("\n")

    for line in text[4:end].split("\n"):
        stripped = line.strip()
        if stripped.startswith("#") and not style:
            continue
        depth = len(line) - len(line.lstrip())
        if key is not None:
            if depth > indent or not stripped:
                block.append(line)
                continue
            flush()
            key, style, block = None, "", []
        match = re.match(r"^([\w-]+):\s*(.*)$", line)
        if not match:
            continue
        name, raw = match.group(1), match.group(2).strip()
        quoted = raw[:1] in ("'", '"') and raw.endswith(raw[:1])
        value = raw[1:-1] if quoted else raw
        if not value or (not quoted and raw in (">", ">-", "|", "|-")):
            key, style, indent = name, "" if quoted else raw, depth
        else:
            data[name] = value
    if key is not None:
        flush()
    return data, text[end + 4:].strip()


def as_list(value: str | None) -> list[str]:
    items = []
    for line in (value or "").split("\n"):
        line = re.sub(r"^-\s+", "", line.strip())
        items += [p.strip().strip("'\"") for p in line.split(",") if p.strip()]
    return items


def check_runner(label: str, data: dict[str, str], report: Report) -> None:
    raw = data.get("runner")
    if not raw:
        return
    # Flat "key: value" lines are enough for the fields checked here.
    runner = {}
    for line in raw.split("\n"):
        match = re.match(r"^([\w-]+):\s*(.*)$", line)
        if match:
            runner[match.group(1)] = match.group(2).strip().strip("'\"")
    rtype = runner.get("type")
    if rtype not in ("pi", "external-cli", "external-job"):
        report.error(f"{label}: invalid runner.type '{rtype}' (expected pi|external-cli|external-job)")
        return
    if rtype == "pi":
        return
    if rtype == "external-cli":
        if not runner.get("command"):
            report.error(f"{label}: external-cli runner requires 'command'")
        if data.get("async") != "true":
            report.error(f"{label}: external-cli runner is async-only: set 'async: true'")
    claude = runner.get("adapter", "").startswith("claude-code")
    unsupported = [f for f in PI_ONLY_FIELDS if f in data and not (claude and f in ("model", "thinking"))]
    if unsupported:
        report.error(f"{label}: {rtype} runner rejects Pi-only fields: {', '.join(unsupported)}")


def check_scripts(label: str, agent_name: str, script_root: Path, body: str, report: Report) -> None:
    for ref in sorted(set(SCRIPT_REF_RE.findall(body))):
        ref_posix = ref.replace("\\", "/")
        if ref_posix.startswith(("scripts/", "./scripts/")):
            report.error(
                f"{label}: bare script path '{ref}': use the full path "
                f"(.pi/agents/scripts/{agent_name}/<script> or ~/.pi/agent/agents/scripts/{agent_name}/<script>)"
            )
            continue

        marker = "/scripts/"
        if marker not in ref_posix:
            continue
        prefix, rest = ref_posix.split(marker, 1)
        prefix = prefix.rstrip("/")
        if not (prefix == "agents" or prefix.endswith("/agents")):
            continue  # a project script, not an agent helper

        parts = rest.split("/")
        if len(parts) != 2:
            report.error(
                f"{label}: script path '{ref}' must use scripts/<agent>/<file> "
                f"(expected scripts/{agent_name}/<file>)"
            )
            continue
        ref_agent, filename = parts
        if ref_agent != agent_name:
            report.error(
                f"{label}: script path '{ref}' belongs to agent '{ref_agent}', not '{agent_name}'"
            )
            continue
        if not filename or filename in (".", ".."):
            report.error(f"{label}: invalid script filename in '{ref}'")
            continue

        if ref_posix.startswith(("/", "~")):
            expanded = Path(os.path.expanduser(ref_posix))
            try:
                same_dir = expanded.parent.resolve() == script_root.resolve()
            except OSError:
                same_dir = False
            if not same_dir:
                report.error(
                    f"{label}: script path '{ref}' does not point to this agent's scripts directory "
                    f"({script_root})"
                )
                continue

        script = script_root / filename
        if not script.is_file():
            report.error(f"{label}: referenced script missing: {ref}")
            continue
        if not os.access(script, os.X_OK):
            report.warn(f"{label}: script not executable: {ref} (run chmod +x)")
        if SCRIPT_PLACEHOLDER in script.read_text(encoding="utf-8", errors="replace"):
            report.error(f"{label}: script is still an unimplemented stub: {ref}")


def layout_info(path: Path) -> tuple[Path | None, bool]:
    """Return the nearest 'agents' discovery root and whether the file is direct."""
    for ancestor in path.resolve().parents:
        if ancestor.name == "agents":
            return ancestor, path.resolve().parent == ancestor
    return None, True


def validate_agent(path: Path, report: Report) -> None:
    label = str(path)
    if not path.is_file():
        report.error(f"{label}: file not found")
        return

    data, body = parse_frontmatter(path.read_text(encoding="utf-8"))
    if data is None:
        report.error(f"{label}: missing or malformed frontmatter (--- ... ---)")
        return

    # --- name ---
    name = data.get("name")
    expected = path.stem
    if not name:
        report.error(f"{label}: missing required field 'name'")
    else:
        name = str(name)
        if not NAME_RE.match(name):
            report.error(f"{label}: invalid name '{name}' (use [a-z0-9-], no leading/trailing/double hyphens)")
        if len(name) > 64:
            report.error(f"{label}: name exceeds 64 characters")
        root, direct = layout_info(path)
        if root is not None and not direct:
            expected = path.parent.name if path.name == "agent.md" else path.stem
        else:
            expected = path.stem
        if expected and name != expected:
            report.warn(f"{label}: name '{name}' does not match agent file '{expected}.md'")

    # --- description ---
    description = data.get("description")
    if not description:
        report.error(f"{label}: missing required field 'description'")
    else:
        description = str(description).strip()
        if len(description) > 1024:
            report.error(f"{label}: description exceeds 1024 characters")
        if len(description) < 20:
            report.warn(f"{label}: description is very short; it drives agent routing")
        if PLACEHOLDER in description.lower() or description.startswith("TODO:"):
            report.error(f"{label}: description is still a placeholder")
        if "''" in description:
            report.warn(f"{label}: description contains '' which pi-subagents keeps as is")

    # --- enums ---
    thinking = data.get("thinking")
    if thinking is not None and str(thinking) not in VALID_THINKING:
        report.warn(f"{label}: unknown thinking '{thinking}' (expected one of {sorted(VALID_THINKING)})")

    mode = data.get("systemPromptMode")
    if mode is None:
        report.warn(f"{label}: 'systemPromptMode' not set (recommended: replace for specialized agents)")
    elif str(mode) not in VALID_PROMPT_MODE:
        report.error(f"{label}: invalid systemPromptMode '{mode}' (expected replace|append)")

    context = data.get("defaultContext")
    if context is not None and str(context) not in VALID_CONTEXT:
        report.error(f"{label}: invalid defaultContext '{context}' (expected fresh|fork)")

    for field in BOOL_FIELDS:
        if field in data and data[field] not in ("true", "false"):
            report.warn(f"{label}: '{field}' must be exactly true or false, got '{data[field]}'")

    # --- tools ---
    tools = as_list(data.get("tools"))
    if not tools:
        report.warn(f"{label}: no 'tools' allowlist set")
    for tool in tools:
        if tool not in KNOWN_TOOLS and not tool.startswith("mcp:") and "/" not in tool:
            report.warn(f"{label}: unknown tool '{tool}' (ignore if an extension provides it)")
    role = data.get("acceptanceRole")
    if role is not None and role not in VALID_ACCEPTANCE:
        report.error(f"{label}: invalid acceptanceRole '{role}' (expected read-only|writer)")
    if any(t in tools for t in ("edit", "write")):
        if role != "writer":
            report.warn(f"{label}: writer agent without 'acceptanceRole: writer'")
        report.note(f"{label}: writer agent, make sure the body declares write boundaries")

    # --- model ---
    model = data.get("model")
    if model is not None and not str(model).strip():
        report.error(f"{label}: 'model' is empty; omit it or use 'inherit'")

    check_runner(label, data, report)
    if data.get("runner"):
        report.warnings = [w for w in report.warnings if "tools' allowlist" not in w]

    # --- body ---
    if not body.strip():
        report.error(f"{label}: empty system prompt body")
    else:
        if "### " not in body:
            report.warn(f"{label}: body has no '### ' sections (recommended: Operational Directives / Output Contract / Boundary Rules)")
        if "json" not in body.lower():
            report.warn(f"{label}: body does not mention a JSON output contract")

    if PLACEHOLDER in body.lower():
        report.error(f"{label}: body still contains a placeholder")

    root, direct = layout_info(path)
    agent_name = str(name) if name else (expected or path.stem)
    if root is not None and not direct:
        target = root / f"{agent_name}.md"
        target_scripts = root / "scripts" / agent_name
        report.error(
            f"{label}: nested agent layout is not supported; move it to {target} "
            f"and its scripts to {target_scripts}/"
        )
    script_root = (root if root is not None else path.resolve().parent) / "scripts" / agent_name
    check_scripts(label, agent_name, script_root, body, report)

    # --- discovery path ---
    posix = path.resolve().as_posix()
    if not any(marker in posix for marker in DISCOVERY_MARKERS):
        report.warn(
            f"{label}: not under a known discovery root "
            "(.pi/agents/<name>.md or ~/.pi/agent/agents/<name>.md)"
        )


def discover(path: Path, all_flag: bool) -> list[Path]:
    if all_flag:
        if not path.is_dir():
            return []
        found = []
        for candidate in sorted(path.rglob("*.md")):
            rel = candidate.relative_to(path)
            if "scripts" in rel.parts:
                continue
            found.append(candidate)
        return found
    if path.is_dir():
        legacy = path / "agent.md"
        if legacy.is_file():
            return [legacy]
        return sorted(path.glob("*.md"))
    return [path]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="validate.py", description="Validate pi-subagents agent definitions.")
    parser.add_argument("path", help="agent Markdown file, legacy agent directory, or directory with --all")
    parser.add_argument("--all", action="store_true", help="validate every agent .md under path (recursive, excluding scripts/)")
    parser.add_argument("--strict", action="store_true", help="treat warnings as failures")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args(argv[1:])

    target = Path(args.path)
    if not target.exists():
        print(f"error: path not found: {target}", file=sys.stderr)
        return 2

    targets = discover(target, args.all)
    if not targets:
        print(f"error: no agent definitions found under {target}", file=sys.stderr)
        return 2

    results = []
    failed = 0
    for agent in targets:
        report = Report()
        validate_agent(agent, report)
        if not report.ok or (args.strict and report.warnings):
            failed += 1
        results.append((agent, report))

    if args.json:
        payload = {
            "agents": [
                {
                    "path": str(agent),
                    "ok": report.ok and not (args.strict and report.warnings),
                    "errors": report.errors,
                    "warnings": report.warnings,
                    "notes": report.notes,
                }
                for agent, report in results
            ],
            "failed": failed,
            "total": len(results),
        }
        print(json.dumps(payload, indent=2))
    else:
        for agent, report in results:
            status = "FAIL" if (not report.ok or (args.strict and report.warnings)) else "PASS"
            print(f"[{status}] {agent}")
            for note in report.notes:
                print(f"  note: {note}")
            for warning in report.warnings:
                print(f"  warn: {warning}")
            for error in report.errors:
                print(f"  ERROR: {error}")
        print()
        print(f"{len(results) - failed}/{len(results)} agent(s) passed")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
