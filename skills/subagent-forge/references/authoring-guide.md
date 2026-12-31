# Authoring guide

## 1. One agent, one job

The parent picks agents by `description`; an agent doing five things is picked
for none. Split distinct responsibilities.

## 2. The description drives routing

Say **what** it does and **when** to use it, with the words a user would use.

Good:

```yaml
description: >-
  Read-only codebase recon: maps relevant files, symbols and risks for a target
  area. Use before planning or implementing in unfamiliar code.
```

Bad: `description: Helps with code.`

## 3. Body structure

```markdown
You are `<name>`: <role in one sentence>.

### Operational Directives
1. <imperative, verifiable rule>

### Output Contract
<one JSON block with a stable shape>

### Boundary Rules
- <what it must not do; when to escalate>
```

No decorative prose: every sentence should change the child's behavior. Do not
repeat the frontmatter. Write in the user's language.

## 4. Tool scope

| Role | Tools |
|---|---|
| Recon / analysis | `read, grep, find, ls` |
| Review with checks | `read, grep, find, ls, bash` |
| Implementation | `read, grep, find, ls, bash, edit, write` |
| Escalation | add `contact_supervisor` |

With `bash` in a read-only agent, allow only non-destructive commands.

## 5. Read-only vs writer

State it in the body, not only in `tools`. Writers declare the exact write
surface (parallel writers need disjoint files) and `acceptanceRole: writer`.

## 6. Context and thinking

`fresh` for reviewers and auditors (no bias from parent history); `fork` when
implementation needs earlier decisions. `low` thinking for high-volume recon,
`high` for planning and review.

## 7. Output contract

One stable shape with status, summary, evidence (command + exit code) and
blockers. Ask for proof, not self-declarations.

## 8. Anti-patterns

Vague description; do-everything agent; writer without a write surface;
read-only agent with `write`; long body without a contract; legacy
`<name>/agent.md` layout; bare `scripts/...` paths instead of
`.pi/agents/scripts/<name>/...`; Pi-only fields on an external runner; `fork`
context for a reviewer.
