<h1 align="center">subagent-forge</h1>

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=rect&color=0d1117&height=130&section=header&text=subagent-forge&fontSize=56&fontColor=e6edf3&fontAlignY=42&desc=Design%2C%20write%2C%20validate%2C%20and%20install%20pi-subagents%20subagents&descAlignY=68&descSize=16&animation=fadeIn" width="100%" alt="subagent-forge — design, write, validate, and install pi-subagents subagents" />

<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&pause=1000&color=38BDF8&center=true&vCenter=true&width=600&lines=Design%2C%20write%2C%20validate%20and%20install%20pi-subagents%20agents;Python%20%2B%20Bash%20tooling%2C%20no%20npm%20required;Schema-accurate%20agent%20frontmatter%20for%20pi-subagents%200.91.0" alt="Animated tagline: design, write, validate and install pi-subagents agents; Python and Bash tooling, no npm required; schema-accurate agent frontmatter for pi-subagents 0.91.0" />

<a href="https://github.com/One4Shell/subagent-forge-skill"><img src="https://img.shields.io/github/stars/One4Shell/subagent-forge-skill?style=for-the-badge&amp;logo=github&amp;logoColor=white" alt="GitHub stars for One4Shell/subagent-forge-skill" /></a>
<a href="https://github.com/One4Shell/subagent-forge-skill"><img src="https://img.shields.io/github/forks/One4Shell/subagent-forge-skill?style=for-the-badge&amp;logo=github&amp;logoColor=white" alt="GitHub forks for One4Shell/subagent-forge-skill" /></a>
<a href="./LICENSE"><img src="https://img.shields.io/github/license/One4Shell/subagent-forge-skill?style=for-the-badge&amp;logo=github&amp;logoColor=white" alt="License: MIT" /></a>
<img src="https://img.shields.io/badge/pi--subagents-0.91.0-2ea44f?style=for-the-badge&amp;logoColor=white" alt="Targets pi-subagents 0.91.0" />
<img src="https://img.shields.io/badge/Python-3-3776ab?style=for-the-badge&amp;logo=python&amp;logoColor=white" alt="Python 3 required for the validator" />

<img src="https://skillicons.dev/icons?i=bash,py,md&amp;theme=light" alt="Technology stack: Bash, Python, Markdown" />

</div>

---

## 📖 Overview

**subagent-forge** is a skill for building ready-to-use **specialized subagents** for the
[`pi-subagents`](https://www.npmjs.com/package/pi-subagents) extension of Pi. It turns a workflow,
a competency, or a set of instructions into a reusable agent with the correct, verified structure:

```text
.pi/agents/
├── <name>.md                  # frontmatter + system prompt
└── scripts/                   # optional deterministic helpers
    └── <name>/
        └── <script>.sh
```

The generated agent is validated against the real `pi-subagents` schema, so it is immediately
selectable by the parent (`subagent({ action: "list" })`) instead of getting stuck on malformed
frontmatter or wrong discovery paths.

> [!NOTE]
> User scope uses `~/.pi/agent/agents/<name>.md` with helpers under
> `~/.pi/agent/agents/scripts/<name>/`.

## ✨ What the skill does

When you activate it (or when Pi selects it automatically), `subagent-forge`:

1. **Captures the intent** — what the agent must do, when the parent should pick it, expected
   input and output.
2. **Interviews you** — scope (project/user), single responsibility, `tools` allowlist,
   read-only vs writer, `fresh`/`fork` context, model/thinking, output contract, need for
   helper scripts.
3. **Designs the layout** — only `<name>.md` by default; adds `scripts/` only when a deterministic
   script really reduces the error margin.
4. **Writes the agent file** — YAML-safe frontmatter plus a structured system prompt
   (Operational Directives / Output Contract / Boundary Rules).
5. **Generates helper scripts if needed** — safe, with exit codes and JSON output, referenced
   from the agent body using full paths.
6. **Validates** — `scripts/validate.py` checks frontmatter, enums, tools, discovery paths and
   referenced scripts.
7. **Installs** — places the agent in the right discovery path and, when needed, proposes model
   overrides in `.pi/settings.json` (`subagents.agentOverrides.<name>.model`).

## 🧱 Tech stack

| Component | Role |
| :--- | :--- |
| **Markdown + YAML** | Agent definitions (`SKILL.md`, `<name>.md` frontmatter) |
| **Bash** | `scripts/init.sh` scaffolder and `install.sh` installer |
| **Python 3** | `scripts/validate.py` validator and `scripts/package_skill.py` packager |

## ⚙️ Requirements

- **Pi** (`pi`).
- The `pi-subagents` extension:

  ```bash
  pi install npm:pi-subagents
  ```

- `python3` for the validation and packaging tooling (recommended `PyYAML`; without it, the
  validator falls back to a parser with fewer checks).
- `bash` for `scripts/init.sh` and `install.sh`.

## 📦 Installation

### Option 1 — From the Git repository (`npx skills`)

```bash
npx skills add One4Shell/subagent-forge-skill --skill subagent-forge
```

### Option 2 — With `install.sh` (no npm required)

```bash
# In the current project → .agents/skills/subagent-forge
./install.sh

# User-level → ~/.agents/skills/subagent-forge
./install.sh --global

# Claude-style → .claude/skills/subagent-forge
./install.sh --claude
```

Additional options: `--dir <path>` (project root), `--path <path>` (custom install path),
`--force` (overwrite existing files).

### Option 3 — Manual

Copy `skills/subagent-forge/` into one of the directories discovered by Pi:

| Scope | Path |
| :--- | :--- |
| User | `~/.agents/skills/subagent-forge/` |
| Project | `.agents/skills/subagent-forge/` |
| Claude | `.claude/skills/subagent-forge/` |

## 🚀 Usage

In natural language:

```text
Create a specialized subagent for <task>.
Turn this workflow into a reusable pi-subagents agent.
Add a helper script to the <name> agent to reduce errors.
Validate and install the <name> agent.
```

Or force the skill explicitly:

```text
/skill:subagent-forge create a read-only "sql-auditor" agent that reviews queries
```

## 🔧 Tooling

Inside `skills/subagent-forge/`:

| File | What it does |
| :--- | :--- |
| `scripts/init.sh` | Scaffolds an agent at `.pi/agents/<name>.md` (plus a helper stub under `.pi/agents/scripts/<name>/` when asked) with pre-filled frontmatter. |
| `scripts/validate.py` | Lints an agent file against the `pi-subagents` schema; supports `--all` on a directory, plus `--strict` and `--json`. |
| `scripts/package_skill.py` | Packages the skill into a distributable `.skill`/`.zip` archive. |

Examples:

```bash
# Minimal scaffold (project scope)
bash skills/subagent-forge/scripts/init.sh \
  --name sql-auditor \
  --description 'Audit SQL queries for missing indexes and N+1 patterns.' \
  --tools 'read, grep, find, ls, bash'

# Scaffold with a Python helper script
bash skills/subagent-forge/scripts/init.sh --name data-checker --with-script py

# User-level scaffold
bash skills/subagent-forge/scripts/init.sh --name sql-auditor --scope user

# Validation
python3 skills/subagent-forge/scripts/validate.py .pi/agents/sql-auditor.md
python3 skills/subagent-forge/scripts/validate.py --all .pi/agents

# Packaging
python3 skills/subagent-forge/scripts/package_skill.py skills/subagent-forge
```

Run `bash skills/subagent-forge/scripts/init.sh --help` for every scaffold option
(`--scope`, `--tools`, `--thinking`, `--context`, `--with-script`, `--force`, …).

### Validation

Typical output for a correct agent:

```text
$ python3 skills/subagent-forge/scripts/validate.py .pi/agents/sql-auditor.md
[PASS] .pi/agents/sql-auditor.md

1/1 agent(s) passed
```

Malformed (non-YAML-safe) frontmatter, an `external-cli` runner without `async: true`, or a
referenced helper script that is missing produce `ERROR` and exit code `1`. Legacy nested
`<name>/agent.md` layouts are rejected: move them to `<name>.md` and their helpers to
`scripts/<name>/`.

After validating, confirm discovery from Pi:

```text
subagent({ action: "list" })
```

## 📁 Project structure

```text
subagent-forge-skill/
├── install.sh                    # installs the skill without npm
├── LICENSE
├── README.md
└── skills/
    └── subagent-forge/
        ├── SKILL.md              # skill entry point and workflow
        ├── scripts/
        │   ├── init.sh
        │   ├── validate.py
        │   └── package_skill.py
        ├── references/
        │   ├── agent-schema.md          # pi-subagents format, fields, discovery
        │   ├── authoring-guide.md       # how to write a good agent
        │   ├── helper-scripts.md        # when and how to add per-agent scripts
        │   ├── examples.md              # complete example agents
        │   └── validation-checklist.md  # manual review checklist
        └── assets/
            ├── agent-template.md.tmpl
            ├── helper-script.sh.tmpl
            └── helper-script.py.tmpl
```

## 📜 License

MIT — see [LICENSE](./LICENSE).

## 🔗 References

- Pi documentation: <https://github.com/badlogic/pi-mono>
- `pi-subagents`: <https://www.npmjs.com/package/pi-subagents>
- Agent Skills specification: <https://agentskills.io/specification>
