#!/usr/bin/env python3
"""Register the checked-out Studio in Codex or in one Antigravity project."""

import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

STUDIO = "wallstreet-explainer-studio"
ROOT = Path(__file__).resolve().parent
ROLES = ("director", "writer", "materials_editor", "art_director", "motion_designer", "editor")


def register(tools, check):
    """Preflight every destination before creating anything. Never replace files."""
    missing = []
    for path, source, content in tools:
        if path.is_symlink() or path.exists():
            if source is not None and path.is_dir() and path.samefile(source):
                continue
            if content is not None and path.is_file() and path.read_bytes() == content:
                continue
            raise ValueError(f"已有同名配置，已保留：{path}\n请核对该路径后再安装。")
        missing.append((path, source, content))
    if check and missing:
        raise ValueError("尚未安装：\n" + "\n".join(str(row[0]) for row in missing))

    for path, source, content in missing:
        path.parent.mkdir(parents=True, exist_ok=True)
        if source is not None:
            path.symlink_to(source, target_is_directory=True)
        else:
            # A concurrent install may win the race. A hard link publishes the
            # complete file atomically, failing if the destination already exists.
            with tempfile.NamedTemporaryFile(dir=path.parent) as pending:
                pending.write(content)
                pending.flush()
                os.link(pending.name, path)
        print(f"已登记 {path}")
    print(f"已核对 {len(tools)} 个入口。")


def bundled_skills():
    folder = ROOT / "antigravity-plugin" / "skills"
    skills = sorted(p for p in folder.iterdir() if p.is_dir() and not p.name.startswith("."))
    for skill in skills:
        if not (skill / "SKILL.md").is_file():
            raise ValueError(f"子 Skill 缺少 SKILL.md：{skill}")
    return skills


def codex_targets():
    home = Path.home()
    skills_dir = home / ".agents" / "skills"
    agent_dir = Path(os.getenv("CODEX_HOME") or home / ".codex") / "agents"
    tools = [(skills_dir / STUDIO, ROOT, None)]
    # The plugin also exposes Studio itself; register the main skill only once.
    for skill in bundled_skills():
        if skill.name != STUDIO:
            tools.append((skills_dir / skill.name, skill, None))
    for role in ROLES:
        filename = f"explainer_studio_{role}.toml"
        tools.append((agent_dir / filename, None, (ROOT / "codex-agents" / filename).read_bytes()))
    return tools


def antigravity_targets(project):
    project = project.expanduser().resolve(strict=True)
    if not project.is_dir():
        raise ValueError(f"请选择已存在的视频工程目录：{project}")
    plugin = ROOT / "antigravity-plugin"
    info = json.loads((plugin / "plugin.json").read_text(encoding="utf-8"))
    if info["name"] != STUDIO:
        raise ValueError("插件名称与发布入口不符")
    for role in ROLES:
        if not (plugin / "agents" / f"explainer_studio_{role}.md").is_file():
            raise ValueError(f"插件缺少岗位：{role}")
    if not any(skill.name == STUDIO for skill in bundled_skills()):
        raise ValueError("插件缺少主 Skill 入口")

    manifest = project / ".agents" / "plugins.json"
    if manifest.exists():
        record = json.loads(manifest.read_text(encoding="utf-8"))
        for entry in record.get("entries", []):
            if isinstance(entry, dict) and set(entry) == {"path"} and (project / entry["path"]).resolve() == plugin:
                return [(manifest, None, manifest.read_bytes())]
        raise ValueError(f"已有清单，已保留：{manifest}\n请在 entries 数组中添加 {json.dumps({'path': str(plugin)}, ensure_ascii=False)}")
    content = json.dumps({"entries": [{"path": str(plugin)}]}, ensure_ascii=False, indent=2) + "\n"
    return [(manifest, None, content.encode("utf-8"))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="仅检查已登记入口")
    parser.add_argument("--antigravity", metavar="PROJECT", type=Path, help="将插件登记到指定的 Antigravity 工程")
    args = parser.parse_args()
    if not (ROOT / "SKILL.md").is_file():
        parser.exit(1, "仓库缺少 SKILL.md。请使用完整检出。\n")
    try:
        items = antigravity_targets(args.antigravity) if args.antigravity is not None else codex_targets()
        register(items, args.check)
    except (OSError, ValueError, KeyError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
