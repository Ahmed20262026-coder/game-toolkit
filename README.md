# game-toolkit

A Claude skill that picks the right open-source tool for games, 3D assets, interfaces and engineering simulation, and downloads it only when a task needs it. It catalogues 91 repositories, each pinned to a commit.

## Use it

**In a Claude Code cloud session:** add this repository when you start the session. The skill loads by itself. Then describe what you want, for example "make a 3D browser game about a warehouse".

**On your own computer**, in Claude Code:

```
/plugin marketplace add Ahmed20262026-coder/game-toolkit
```

```
/plugin install game-toolkit@game-toolkit
```

## Use the script directly

```bash
python3 .claude/skills/game-toolkit/scripts/toolkit.py list 3d
```

| Command | What it does |
|---|---|
| `list WORD` | Finds tools by area or word |
| `get KEY` | Downloads a tool at its pinned commit |
| `env NAME` | Builds a Python environment: `cad`, `blender`, `turbo`, `motor` or `scan` |
| `mcp KEY --write` | Adds an MCP server to `.mcp.json` |

## Files

- `.claude/skills/game-toolkit/SKILL.md`: which tool to use for which job
- `.claude/skills/game-toolkit/references/catalog.json`: every repository, its commit, where it runs and license notes
- `.claude/skills/game-toolkit/scripts/toolkit.py`: the download script

The catalogued tools belong to their authors and keep their own licenses. Check them before you release a game.
