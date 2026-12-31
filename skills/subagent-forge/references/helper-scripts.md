# Helper scripts

Scripts move deterministic, fragile steps out of the prompt. They do not replace
judgment.

## 1. When to add one

Only for steps that are deterministic (parsing, normalization, checksums),
fragile (strict formats, dates, complex regex), mechanically repetitive, or
checkable by exit code. Not for a single command `bash` already handles. In
doubt, keep it in the prompt.

## 2. Rules

- `bash` for orchestration, `python3` for parsing and structured I/O.
- Shebang and `chmod +x`.
- Meaningful exit codes; JSON on stdout, diagnostics on stderr; idempotent.
- Declare dependencies in the agent body and fail with a clear message.

## 3. Paths

Two different things:

- **Where the script lives**: under the discovery root, in a per-agent folder:
  Project: `.pi/agents/scripts/<name>/<script>.sh`.
  User: `~/.pi/agent/agents/scripts/<name>/<script>.sh`.
- **How the agent calls the script**: full path in the body, because the child
  runs from the project directory. A bare `scripts/<file>` path is invalid.
- **How the script finds its own support files**: from its location, never from
  `cwd` (`Path(__file__).resolve().parent`, or
  `"$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"`).

The validator rejects bare `scripts/...` references, paths pointing to another
agent, missing files and nested `scripts/<name>/<nested>/...` layouts. Project
paths assume the child starts at the project root.

## 4. Safety

Scripts share the agent's boundaries: no writes out of scope, no network or
destructive commands unless required, no git state changes or package installs,
validate arguments, never `eval` input.

## 5. Stubs

`init.sh --with-script sh|py` copies a stub into `scripts/<name>/`. Replace its
`TODO: implement the deterministic step` line, or validation fails. Shell is
the primary documented form; Python helpers use the same directory with `.py`.
