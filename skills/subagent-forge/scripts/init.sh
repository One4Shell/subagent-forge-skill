#!/usr/bin/env bash
# init.sh — scaffold a pi-subagents agent.
#
# Creates <base>/.pi/agents/<name>.md (project scope) or
# <base>/.pi/agent/agents/<name>.md (user scope), optionally with a helper
# script under <base>/.pi/agents/scripts/<name>/ (or the user equivalent).
#
# The description is rendered as a folded block scalar (>-), so apostrophes,
# colons and quotes need no escaping.
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
SKILL_DIR="$(dirname -- "$SCRIPT_DIR")"
ASSETS_DIR="${SKILL_DIR}/assets"

NAME=""
DESCRIPTION=""
SCOPE="project"
BASE_DIR=""
TOOLS="read, grep, find, ls"
THINKING="high"
CONTEXT="fresh"
SYSTEM_PROMPT_MODE="replace"
ALIASES="[]"
WITH_SCRIPT=""
FORCE=0

usage() {
  cat <<'EOF'
Usage: init.sh --name <agent-name> [options]

Required:
  --name <name>                Agent name (lowercase, hyphens, [a-z0-9-], <=64)

Common options:
  --description <text>         What the agent does and when to use it
  --scope project|user         Install scope (default: project)
  --dir <path>                 Base directory (default: cwd for project, $HOME for user)
  --tools <list>               Tool allowlist (default: "read, grep, find, ls")
  --thinking <level>           off|minimal|low|medium|high|xhigh|max (default: high)
  --context fresh|fork         (default: fresh)
  --system-prompt-mode replace|append   (default: replace)
  --aliases <list>             Alternative names (default: none)
  --with-script sh|py          Also create a helper script stub
  --force                      Overwrite an existing agent file
  -h, --help                   Show this help
EOF
}

die() { echo "error: $*" >&2; exit 1; }

while [[ $# -gt 0 ]]; do
  case "$1" in
    --name) NAME="${2:-}"; shift 2 ;;
    --description) DESCRIPTION="${2:-}"; shift 2 ;;
    --scope) SCOPE="${2:-}"; shift 2 ;;
    --dir) BASE_DIR="${2:-}"; shift 2 ;;
    --tools) TOOLS="${2:-}"; shift 2 ;;
    --thinking) THINKING="${2:-}"; shift 2 ;;
    --context) CONTEXT="${2:-}"; shift 2 ;;
    --system-prompt-mode) SYSTEM_PROMPT_MODE="${2:-}"; shift 2 ;;
    --aliases) ALIASES="${2:-}"; shift 2 ;;
    --with-script) WITH_SCRIPT="${2:-}"; shift 2 ;;
    --force) FORCE=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown option: $1 (see --help)" ;;
  esac
done

[[ -n "$NAME" ]] || die "--name is required"
[[ "$NAME" =~ ^[a-z0-9]+(-[a-z0-9]+)*$ ]] || die "invalid --name '$NAME': use lowercase letters, digits and single hyphens"
[[ ${#NAME} -le 64 ]] || die "--name must be <=64 characters"
[[ -n "$DESCRIPTION" ]] || DESCRIPTION="TODO: describe what this agent does and when to use it."
[[ "$DESCRIPTION" != *$'\n'* ]] || die "--description must be a single line"
[[ "$SCOPE" == "project" || "$SCOPE" == "user" ]] || die "--scope must be 'project' or 'user'"
[[ "$THINKING" =~ ^(off|minimal|low|medium|high|xhigh|max)$ ]] || die "--thinking must be off, minimal, low, medium, high, xhigh or max"
[[ "$CONTEXT" =~ ^(fresh|fork)$ ]] || die "--context must be 'fresh' or 'fork'"
[[ "$SYSTEM_PROMPT_MODE" =~ ^(replace|append)$ ]] || die "--system-prompt-mode must be 'replace' or 'append'"
case "$WITH_SCRIPT" in ""|sh|py) ;; *) die "--with-script must be 'sh' or 'py'" ;; esac

# --- resolve destination -----------------------------------------------------
if [[ -z "$BASE_DIR" ]]; then
  if [[ "$SCOPE" == "project" ]]; then
    BASE_DIR="$(pwd)"
  else
    BASE_DIR="$HOME"
  fi
fi
[[ -d "$BASE_DIR" ]] || die "--dir '$BASE_DIR' is not a directory"

if [[ "$SCOPE" == "project" ]]; then
  AGENT_FILE="${BASE_DIR%/}/.pi/agents/${NAME}.md"
  SCRIPT_ROOT="${BASE_DIR%/}/.pi/agents/scripts/${NAME}"
  DISCOVERY_ROOT=".pi/agents"
else
  AGENT_FILE="${BASE_DIR%/}/.pi/agent/agents/${NAME}.md"
  SCRIPT_ROOT="${BASE_DIR%/}/.pi/agent/agents/scripts/${NAME}"
  DISCOVERY_ROOT="~/.pi/agent/agents"
fi

if [[ -e "$AGENT_FILE" && $FORCE -eq 0 ]]; then
  die "destination already exists: $AGENT_FILE (use --force to overwrite)"
fi
mkdir -p "$(dirname -- "$AGENT_FILE")"

# --- derived body values -----------------------------------------------------
ROLE="${DESCRIPTION%.}"
# Path the child will type: it runs from the project directory, not the agent's.
if [[ "$SCOPE" == "project" ]]; then
  SCRIPT_PATH=".pi/agents/scripts/${NAME}"
elif [[ "${BASE_DIR%/}" == "${HOME%/}" ]]; then
  SCRIPT_PATH="~/.pi/agent/agents/scripts/${NAME}"
else
  SCRIPT_PATH="$(cd -- "$(dirname -- "$AGENT_FILE")" && pwd)/scripts/${NAME}"
fi
DIRECTIVE_1="Do the task assigned by the parent and stay within your scope."
DIRECTIVE_2="Before reporting completion, verify the result and include the evidence (commands and exit codes)."
DIRECTIVE_3="If the task is ambiguous or out of scope, stop and report the blocker."
if [[ "$WITH_SCRIPT" == "sh" ]]; then
  DIRECTIVE_3="To verify, run \`bash ${SCRIPT_PATH}/check.sh <arg>\` (exit code 0 = success) and report the evidence."
elif [[ "$WITH_SCRIPT" == "py" ]]; then
  DIRECTIVE_3="To verify, run \`python3 ${SCRIPT_PATH}/check.py <arg>\` (exit code 0 = success) and report the evidence."
fi
if [[ "$TOOLS" =~ (^|[^a-z_])(edit|write)($|[^a-z_]) ]]; then
  ACCEPTANCE_ROLE="writer"
  BOUNDARY_1="Write only inside the agreed scope; if you need to write elsewhere, escalate to the parent."
else
  ACCEPTANCE_ROLE="read-only"
  BOUNDARY_1="You are READ-ONLY: do not modify files; run only non-destructive commands."
fi

TEMPLATE="${ASSETS_DIR}/agent-template.md.tmpl"
[[ -f "$TEMPLATE" ]] || die "template not found: $TEMPLATE"

OUT="$AGENT_FILE"

# --- render ------------------------------------------------------------------
TMP_TEMPLATE="$(mktemp)"
TMP_OUT="$(mktemp)"
trap 'rm -f "$TMP_TEMPLATE" "$TMP_OUT"' EXIT
cp "$TEMPLATE" "$TMP_TEMPLATE"

render() {
  # $1=file, then K=V pairs for KEY VALUE substitution
  local file="$1"; shift
  if command -v python3 >/dev/null 2>&1; then
    python3 - "$file" "$@" <<'PY'
import sys

path = sys.argv[1]
pairs = {}
for arg in sys.argv[2:]:
    key, _, value = arg.partition("=")
    pairs[key] = value

with open(path, encoding="utf-8") as fh:
    text = fh.read()

for key, value in pairs.items():
    text = text.replace(key, value)

sys.stdout.write(text)
PY
  else
    local text
    text="$(cat "$file")"
    local pair key value
    for pair in "$@"; do
      key="${pair%%=*}"
      value="${pair#*=}"
      text="${text//"$key"/$value}"
    done
    printf '%s' "$text"
  fi
}

render "$TMP_TEMPLATE" \
  "__NAME__=$NAME" \
  "__DESCRIPTION__=$DESCRIPTION" \
  "__ALIASES__=$ALIASES" \
  "__THINKING__=$THINKING" \
  "__CONTEXT__=$CONTEXT" \
  "__ACCEPTANCE_ROLE__=$ACCEPTANCE_ROLE" \
  "__SYSTEM_PROMPT_MODE__=$SYSTEM_PROMPT_MODE" \
  "__TOOLS__=$TOOLS" \
  "__ROLE__=$ROLE" \
  "__DIRECTIVE_1__=$DIRECTIVE_1" \
  "__DIRECTIVE_2__=$DIRECTIVE_2" \
  "__DIRECTIVE_3__=$DIRECTIVE_3" \
  "__BOUNDARY_1__=$BOUNDARY_1" > "$OUT"

echo "created: $OUT"

# --- optional helper script --------------------------------------------------
if [[ -n "$WITH_SCRIPT" ]]; then
  mkdir -p "$SCRIPT_ROOT"
  if [[ "$WITH_SCRIPT" == "sh" ]]; then
    SRC="${ASSETS_DIR}/helper-script.sh.tmpl"
    DST="${SCRIPT_ROOT}/check.sh"
    SCRIPT_NAME="check.sh"
  else
    SRC="${ASSETS_DIR}/helper-script.py.tmpl"
    DST="${SCRIPT_ROOT}/check.py"
    SCRIPT_NAME="check.py"
  fi
  [[ -f "$SRC" ]] || die "helper template not found: $SRC"
  cp "$SRC" "$DST"
  render "$DST" \
    "__DESCRIPTION__=Helper script for the ${NAME} agent." \
    "__SCRIPT_NAME__=${SCRIPT_NAME}" > "${DST}.rendered"
  mv "${DST}.rendered" "$DST"
  chmod +x "$DST"
  echo "created: $DST"
fi

# --- next steps --------------------------------------------------------------
cat <<EOF

Agent scaffolded at: $AGENT_FILE
Discovery root:      ${DISCOVERY_ROOT}/**

Next steps:
  1. Fill in the body of the agent file (directives, output contract, boundaries).
  2. Validate:  python3 "${SCRIPT_DIR}/validate.py" "$AGENT_FILE"
  3. Verify discovery:  subagent({ action: "list" })
EOF

if [[ "$SCOPE" == "project" ]]; then
  cat <<EOF

Optional model override in .pi/settings.json:
  {
    "subagents": {
      "agentOverrides": {
        "${NAME}": { "model": "inherit" }
      }
    }
  }
EOF
fi
