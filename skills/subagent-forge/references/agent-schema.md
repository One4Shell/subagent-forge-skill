# Agent schema (pi-subagents 0.91.0)

An agent is a Markdown file: frontmatter between `---` lines, then the system
prompt. Convention here: `.pi/agents/<name>.md` (project) or
`~/.pi/agent/agents/<name>.md` (user). Helper scripts sit outside the discovery
file at `.pi/agents/scripts/<name>/<script>.sh` (or the user equivalent).
Discovery is recursive, but the skill uses flat files and rejects legacy
`<name>/agent.md` layouts.

## 1. Discovery and precedence

Lowest to highest: builtin, installed packages, user
(`~/.pi/agent/agents/**/*.md`), project (`.pi/agents/**/*.md`). Precedence is by
runtime name. Legacy `.agents/**/*.md` is still read. Extra roots:
`subagents.agentScanDirs` in `.pi/settings.json`.

## 2. Frontmatter fields

| Field | Values | Notes |
|---|---|---|
| `name` | string, **required** | `[a-z0-9-]`, ≤64 (this skill's rule), equal to file stem |
| `description` | string, **required** | what + when; drives routing; keep ≤1024 |
| `aliases` | comma list or `- item` list | alternative names |
| `tools` | list | strict allowlist: `read, grep, find, ls, bash, edit, write`, `subagent`, `contact_supervisor`, `mcp:...` |
| `excludeTools` | list | deny-list |
| `model` | id or `inherit` | |
| `thinking` | `off`, `minimal`, `low`, `medium`, `high`, `xhigh`, `max` | |
| `systemPromptMode` | `replace` (default), `append` | |
| `defaultContext` | `fresh`, `fork` | |
| `acceptanceRole` | `read-only`, `writer` | custom writers must declare `writer`; does not grant tools |
| `inheritProjectContext`, `inheritSkills`, `inheritGlobalContext` | `true`/`false` | |
| `skills`, `skillPath` | list | give the child specific skills |
| `defaultReads`, `output` | path(s) | |
| `defaultProgress`, `async` | `true`/`false` | |
| `timeoutMs`, `toolTimeoutMs`, `maxSubagentDepth` | integer | |
| `runner` | nested map | see §4 |

## 3. Parser rules (not full YAML)

pi-subagents reads frontmatter line by line:

- Every value is a string; booleans must be exactly `true` or `false`.
- Only the outer quotes are removed. `''` is **not** turned into `'`.
- Trailing `# comments` stay part of the value.
- `>-`, `>`, `|`, `|-` block scalars work.
- `runner` and `acceptance` blocks are parsed as real YAML.

For free text such as `description`, use a folded block. It needs no escaping,
whatever apostrophes or colons it contains:

```yaml
description: >-
  Analizza l'output: report settimanali e mensili.
```

## 4. External runners

```yaml
---
name: codex-analyst
description: Read-only analysis through the installed Codex CLI
runner:
  type: external-cli
  adapter: codex-exec
  command: codex
  promptDelivery: stdin
async: true
---
Analyze the task in read-only mode. Return a concise answer with evidence.
```

- `runner.type`: `pi`, `external-cli`, `external-job`.
- `external-cli` needs `command`, runs one-shot and async-only (set `async: true`).
- Pi-only fields (`tools`, `model`, `thinking`, `skills`, `extensions`...) make
  the agent **fail to load**. Claude Code adapters accept `model` and `thinking`.

## 5. Model resolution

Per-run override, then settings overrides, frontmatter `model`,
`subagents.defaultModel`, parent model.

## 6. Safety boundaries

One writer per file or worktree. No `subagent` tool unless fanout is intended.
Read-only agents list only read tools and forbid writes in the body. Writers do
no commits, pushes, destructive commands or installs unless the task asks.
