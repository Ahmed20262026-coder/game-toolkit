#!/usr/bin/env python3
"""Find, fetch and connect the tools in catalog.json. Standard library only.

  toolkit.py list [AREA|WORD]     show matching tools
  toolkit.py get KEY              fetch a repo at its pinned commit, print its skill files
  toolkit.py env NAME             build a Python environment (cad, blender, turbo, motor, scan)
  toolkit.py mcp KEY [--write]    print an MCP entry, or add it to ./.mcp.json
"""
import json, os, pathlib, shutil, subprocess, sys

CAT = json.loads((pathlib.Path(__file__).parent.parent / "references/catalog.json").read_text())
HOME = pathlib.Path(os.environ.get("GAME_TOOLKIT_HOME", pathlib.Path.home() / ".cache/game-toolkit"))

ENVS = {
    "cad": ("3.12", ["cadquery==2.8.0", "pyvista==0.49.3", "mitsuba==3.10.0", "warp-lang==1.20.1"]),
    "blender": ("3.13", ["bpy==5.3.1", "pillow==13.0.0"]),
    "turbo": ("3.12", ["pyturbo-aero==1.3.8", "turbo-design==1.4.4"]),
    "motor": ("3.10", ["pyleecan==1.5.2"]),
    "scan": ("3.12", ["pycolmap==4.2.1", "mfem==4.10.0.3"]),
}
MCPS = {
    "serena": ["uvx", "--from", "serena-agent==2.1.0", "serena", "start-mcp-server", "--context", "ide-assistant",
               "--enable-web-dashboard", "false"],
    "context7": ["npx", "-y", "@upstash/context7-mcp@4.9.22"],
    "agent-lsp": ["npx", "-y", "@blackwell-systems/agent-lsp@0.30.3"],
    "ast-grep-mcp": ["uvx", "--from", "git+https://github.com/ast-grep/ast-grep-mcp@{commit}", "ast-grep-server"],
    "codemogger": ["npx", "-y", "codemogger@0.1.5", "mcp"],
    "code-index": ["uvx", "code-index-mcp==2.17.2"],
    "repomix": ["npx", "-y", "repomix@1.20.0", "--mcp"],
    "sculta": ["npx", "-y", "-p", "sculta-3d@0.6.0", "sculta-mcp", "--root", "."],
    "unity": ["uvx", "--from", "mcpforunityserver==10.4.1", "mcp-for-unity", "--transport", "stdio"],
    "mcp-for-blender": ["uvx", "mcp-for-blender==2.7.1"],
    "blenderwright": ["uvx", "blenderwright==3.1.1"],
}


def die(msg):
    sys.exit("toolkit: " + msg)


def find(key):
    return next((t for t in CAT if t["key"] == key), None) or die(f"no tool named {key!r}; try `list`")


def git(where, *args):
    r = subprocess.run(["git", "-C", str(where), *args], capture_output=True, text=True,
                       env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    if r.returncode:
        raise RuntimeError(r.stderr.strip()[-400:])
    return r.stdout.strip()


def cmd_list(word=""):
    w = word.lower()
    for t in CAT:
        if w == t["area"] or w in " ".join((t["key"], t["repo"], t["area"], t["kind"], t["note"])).lower():
            print(f"{t['key']:17}{t['area']:12}{t['kind']:9}{t['runs']:9}{t['note']}")


def cmd_get(key):
    t = find(key)
    if t["runs"] in ("gpu", "build"):
        print(f"note: {key} runs on: {t['runs']}. This fetches the source only.", file=sys.stderr)
    dest = HOME / "repos" / key
    have = None
    if (dest / ".git").exists():
        try:
            have = git(dest, "rev-parse", "HEAD")
        except RuntimeError:
            pass
    if have != t["commit"]:
        tmp = dest.with_name(key + ".part")
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
        try:
            git(tmp, "init", "-q")
            git(tmp, "remote", "add", "origin", f"https://github.com/{t['repo']}")
            git(tmp, "fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", t["commit"])
            if t["path"] not in ("", "."):
                git(tmp, "sparse-checkout", "set", "--no-cone", f"/{t['path']}/", "/README.md", "/LICENSE*")
            git(tmp, "checkout", "-q", "FETCH_HEAD")
        except RuntimeError as e:
            shutil.rmtree(tmp, ignore_errors=True)
            die(f"could not fetch {t['repo']}: {e}")
        shutil.rmtree(dest, ignore_errors=True)
        tmp.rename(dest)
    print(dest)
    root = dest / t["path"] if t["path"] else dest
    for f in sorted(root.rglob("SKILL.md")):
        if "/subskills/" not in str(f):
            print(f)


def cmd_env(name):
    if name not in ENVS:
        die("environments: " + ", ".join(ENVS))
    if not shutil.which("uv"):
        die("uv is not installed (pip install uv)")
    ver, pkgs = ENVS[name]
    d = HOME / "envs" / name
    py = d / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not py.exists():
        subprocess.run(["uv", "venv", "-q", "--python", ver, str(d)], check=True)
    subprocess.run(["uv", "pip", "install", "-q", "--python", str(py), *pkgs], check=True)
    print(py)


def cmd_mcp(key, flag=""):
    t = find(key)
    if key == "rigby2d":
        die("rigby2d: `get rigby2d` for the skill. Its MCP server needs a full clone, `npm ci --ignore-scripts`, "
            "then `node src/mcp/server.js`")
    if key not in MCPS:
        die("MCP servers: " + ", ".join(MCPS))
    argv = [a.replace("{commit}", t["commit"]) for a in MCPS[key]]
    entry = {"command": argv[0], "args": argv[1:]}
    if key == "context7":
        entry["env"] = {"NODE_USE_ENV_PROXY": "1"}
    if flag != "--write":
        print(json.dumps({"mcpServers": {key: entry}}, indent=2))
        return
    p = pathlib.Path(".mcp.json")
    cfg = json.loads(p.read_text()) if p.exists() else {}
    cfg.setdefault("mcpServers", {})[key] = entry
    p.write_text(json.dumps(cfg, indent=2) + "\n")
    print(f"added {key} to {p.resolve()}; it loads in the next session started there")


if __name__ == "__main__":
    a = sys.argv[1:]
    fn = globals().get("cmd_" + a[0]) if a else None
    if not fn or (a[0] != "list" and len(a) < 2):
        die(__doc__)
    fn(*a[1:])
