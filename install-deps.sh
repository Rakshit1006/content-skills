#!/usr/bin/env bash
# Install the third-party skills reel-studio works alongside, linked into ~/.claude/skills.
# Each repo was read before adding; none needs an API key. Re-run to update.
set -euo pipefail
EXT=${EXT:-$HOME/.claude/ext}; SK=$HOME/.claude/skills
mkdir -p "$EXT" "$SK"
get() { [ -d "$EXT/$2/.git" ] && git -C "$EXT/$2" pull -q || git clone -q --depth 1 "https://github.com/$1" "$EXT/$2"; }

get heygen-com/hyperframes hyperframes                    # HyperFrames: renders reel-studio's compositions
get Jakeschincariol/instagram-agent-skill ig-agent        # /ig-reel, /ig-viral, /ig-caption ... (offline tools)
get sergebulaev/instagram-skills instagram-skills         # drafting only unless you add a Publora key
get tenfoldmarc/video-edit-skill video-edit               # /video-edit: talking-head reels, faster-whisper
get remotion-dev/claude-code-plugin remotion              # Remotion skills (docs only)

for d in "$EXT"/hyperframes/skills/*/ "$EXT"/ig-agent/skills/ig-*/ "$EXT"/remotion/skills/*/; do ln -sfn "$d" "$SK/$(basename "$d")"; done
ln -sfn "$EXT/instagram-skills" "$SK/instagram-marketing"
ln -sfn "$EXT/video-edit" "$SK/video-edit"
command -v hyperframes >/dev/null || npm install -g hyperframes
python3 "$EXT/video-edit/scripts/setup.py" | tail -3       # builds its venv + downloads 6 SFX
echo "skills linked into $SK - restart Claude to load the slash commands"
