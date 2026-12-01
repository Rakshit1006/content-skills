# content-skills

Claude skills for @raxitsings content.

| Skill                               | What it does                                                                                       |
| ----------------------------------- | -------------------------------------------------------------------------------------------------- |
| [reel-studio](reel-studio/SKILL.md) | Raw singing-cover clip + lyrics -> graded, captioned, hooked 9:16 reel with a 10 fps quality check |

## Use

```bash
git clone https://github.com/Rakshit1006/content-skills ~/content-skills
bash ~/content-skills/reel-studio/setup.sh
ln -sfn ~/content-skills/reel-studio ~/.claude/skills/reel-studio
```

Then drop footage + lyrics in a chat and ask for a reel.

Companion skills (HyperFrames, Instagram agent + marketing packs, /video-edit, Remotion):

```bash
bash ~/content-skills/install-deps.sh
```

Fonts are from Google Fonts (OFL / Apache 2.0). Face model: OpenCV Zoo YuNet (MIT).
