# Agent Skills

Shared repository of reusable Agent Skills for Codex, Gemini CLI, and Google Antigravity.

## Structure

```text
skills/
└── <skill-name>/
    ├── SKILL.md
    ├── assets/
    ├── references/
    └── scripts/
```

## Installation

Run once per machine (safe to re-run whenever new skills are added):

```bash
./install.sh
```

This script links every skill in `skills/` to:

- `~/.agents/skills/<skill-name>` (Codex and Gemini CLI user scope)
- `~/.codex/skills/<skill-name>` (Codex compatibility path)
- `~/.gemini/config/skills.json` (Google Antigravity global skill registry)

Because links point directly to this repository, `git pull` updates all agents at once.
