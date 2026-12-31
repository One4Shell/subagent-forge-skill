# Validation checklist

Run after `scripts/validate.py`; covers what a linter cannot judge.

## Routing
- [ ] `description` says what and when, with the user's likely words.
- [ ] No name or alias clashes with another agent.

## Role and prompt
- [ ] One responsibility; identity line matches it.
- [ ] Directives are numbered and imperative.
- [ ] One stable output shape that asks for evidence.
- [ ] Clear boundaries and escalation rules.

## Safety
- [ ] Tools are the minimum for the role.
- [ ] Read-only: no `edit`/`write`, no write instructions.
- [ ] Writer: declared write surface and `acceptanceRole: writer`.
- [ ] Scripts stay in scope and validate input.

## Final proof
- [ ] Agent is a flat `<name>.md` file; helpers are under `scripts/<name>/`.
- [ ] Validator exits 0 and every warning is justified.
- [ ] `subagent({ action: "list" })` shows the agent.
- [ ] A natural request selects it, and a trial run returns the expected shape.

If an item cannot be met, report the blocker instead of calling the agent ready.
