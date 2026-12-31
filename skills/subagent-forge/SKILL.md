---
name: subagent-forge
description: >-
  Design, write, validate, and install specialized pi-subagents subagents
  (Markdown agent definitions for the pi-subagents extension). Use this
  whenever the user wants to create a new subagent, turn a workflow or set of
  instructions into a reusable subagent, scaffold an agent at
  .pi/agents/<name>.md, add deterministic helper scripts under
  .pi/agents/scripts/<name>/,
  choose the right frontmatter (tools, model, thinking, context, runner), or
  review/validate/install an existing agent, even if they only say "make a
  reusable agent for this" or "turn this into a subagent".
license: MIT
---

# subagent-forge

Build reusable, validated subagents for Pi's `pi-subagents` extension
(rules here match version 0.91.0):

```
.pi/agents/
├── <name>.md               # frontmatter + system prompt
└── scripts/                # optional deterministic helpers
    └── <name>/
        └── <script>.sh
```

User scope uses `~/.pi/agent/agents/<name>.md` and
`~/.pi/agent/agents/scripts/<name>/<script>.sh`.

Only use this when the deliverable is a reusable agent, not a one-off answer.
Talk to the user, and write each agent's `description` and body, in the user's
language unless they ask otherwise.

## References

Paths are relative to this skill's directory. Read before writing an agent:

- `references/agent-schema.md` (required): fields, parser rules, discovery, runners.
- `references/authoring-guide.md` (required): routing, tool scope, prompt structure.
- `references/helper-scripts.md`: when and how to add scripts.
- `references/examples.md`: complete agents to imitate.
- `references/validation-checklist.md`: manual review after the validator.

## Workflow

### 1. Capture intent

Take from the conversation what is already known, then ask only what is missing:

1. What must the agent do, in one sentence?
2. When should the parent pick it?
3. What does it output, in which format?
4. Is it read-only or a writer?

Do not skip this: an agent built on wrong assumptions is worse than none.

### 2. Decide

- **Scope**: project (`.pi/agents/`, default) or user (`~/.pi/agent/agents/`).
- **Name**: lowercase and hyphens, ≤64, equal to the file name without `.md`.
- **One responsibility**: if two emerge, propose two agents.
- **Tools**: minimum allowlist. Read-only: `read, grep, find, ls` (+ `bash` only
  for safe checks). Writer: add `edit, write` and `acceptanceRole: writer`.
- **Context**: `fresh` for reviewers/auditors, `fork` for implementation.
- **Model/thinking**: `inherit`; `low` for cheap recon, `high` for planning/review.
- **Output contract**: usually one final fenced JSON block.
- **Helper scripts**: only if they make a deterministic or fragile step safer.

Ask when a choice is ambiguous and consequential.

### 3. Scaffold

Run from the project root (`<skill>` is this skill's directory):

```bash
bash <skill>/scripts/init.sh --name <name> --description 'What it does. Use when...' \
  --tools 'read, grep, find, ls, bash'
# --scope user      install under ~/.pi/agent/agents
# --with-script py  add a helper stub (sh or py)
```

### 4. Write `<name>.md`

Fill the body: one identity line, then `### Operational Directives` (numbered,
imperative), `### Output Contract` (exact JSON shape), `### Boundary Rules`.

### 5. Implement helpers, if any

Replace the stub logic. In the body, always give the **full path**
(`.pi/agents/scripts/<name>/check.sh`, or `~/.pi/agent/agents/scripts/<name>/check.sh`
for user scope): the child runs from the project directory, so `scripts/check.sh`
fails. Python helpers keep the same layout with `.py`. If you move or rename the
agent, update these paths.

### 6. Validate

```bash
python3 <skill>/scripts/validate.py .pi/agents/<name>.md
python3 <skill>/scripts/validate.py --all .pi/agents
```

Fix every error and review every warning, then run the manual checklist.
Placeholders and unimplemented script stubs are errors.

### 7. Verify discovery

```text
subagent({ action: "list" })
```

The agent must appear with its declared `name`. An agent missing `name` or
`description` is skipped silently. The validator rejects legacy nested
`<name>/agent.md` files; move them to `<name>.md` and their helpers to
`scripts/<name>/`. Propose model overrides in `.pi/settings.json`
(`subagents.agentOverrides.<name>.model`) only if the user wants them.
