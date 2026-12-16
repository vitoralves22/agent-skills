#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_DIR="$REPO_DIR/skills"

mkdir -p "$HOME/.agents/skills" "$HOME/.codex/skills" "$HOME/.gemini/config"

for skill in "$SKILLS_DIR"/*/; do
  [ -f "${skill}SKILL.md" ] || continue
  name="$(basename "$skill")"
  target="${skill%/}"
  ln -sfn "$target" "$HOME/.agents/skills/$name"
  ln -sfn "$target" "$HOME/.codex/skills/$name"
done

python3 - "$HOME/.gemini/config/skills.json" "$SKILLS_DIR" <<'PY'
import json
import sys
from pathlib import Path

config_path = Path(sys.argv[1])
skills_dir = sys.argv[2]

data = {}
if config_path.exists():
    text = config_path.read_text(encoding="utf-8").strip()
    if text:
        data = json.loads(text)

entries = data.get("entries", [])
if not any(isinstance(e, dict) and e.get("path") == skills_dir for e in entries):
    entries.append({"path": skills_dir})
data["entries"] = entries

config_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
PY

echo "Skills linked from $SKILLS_DIR:"
echo "  - $HOME/.agents/skills"
echo "  - $HOME/.codex/skills"
echo "  - $HOME/.gemini/config/skills.json"
