#!/usr/bin/env bash
# Install bookforge skills as symlinks into the universal agent-skills dir
# (~/.agents/skills) and Claude Code's dir (~/.claude/skills).
# Usage: ./scripts/install_skills.sh [--uninstall]
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILLS_SRC="$REPO_DIR/skills"
AGENTS_DIR="$HOME/.agents/skills"
CLAUDE_DIR="$HOME/.claude/skills"

SKILLS=(book_make book_theme book_pdf book_img book_md book_org)

if [[ "${1:-}" == "--uninstall" ]]; then
  for s in "${SKILLS[@]}"; do
    rm -f "$AGENTS_DIR/$s" "$CLAUDE_DIR/$s"
    echo "removed: $s"
  done
  exit 0
fi

mkdir -p "$AGENTS_DIR" "$CLAUDE_DIR"
for s in "${SKILLS[@]}"; do
  ln -sfn "$SKILLS_SRC/$s" "$AGENTS_DIR/$s"
  ln -sfn "$SKILLS_SRC/$s" "$CLAUDE_DIR/$s"
  echo "linked: $s -> $SKILLS_SRC/$s"
done

echo ""
echo "✅ installed ${#SKILLS[@]} skills (universal: ~/.agents/skills, Claude Code: ~/.claude/skills)"
echo "   Codex は ~/.agents/skills を直接読むため追加作業は不要"
