#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WorkBuddy 专家包：静态自检 / 打包 / 本地安装同步。

在仓库任意位置执行都可以（脚本按自身位置定位仓库根）：

    python tools/package.py                 # 自检 + 打包到 dist/
    python tools/package.py --check          # 只自检，不产出文件
    python tools/package.py --install        # 打包 + 覆盖同步到本机专家目录
    python tools/package.py --out-dir D:/out # 自定义 zip 输出目录

版本号唯一来源：.codebuddy-plugin/plugin.json 的 version 字段。
输出文件名：<name>-v<version>.zip，zip 内统一加 <name>/ 前缀。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import zipfile
from datetime import datetime
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
META = ROOT / ".codebuddy-plugin" / "plugin.json"

# 仓库里的开发辅助内容，不进入专家包
DEV_TOP = {
    ".git", ".github", "tools", "dist", ".gitignore", "CONTRIBUTING.md",
    ".editorconfig", ".gitattributes", ".pre-commit-config.yaml",
}
SKIP_PARTS = {"__pycache__", ".pytest_cache", ".mypy_cache", ".idea", ".vscode"}
SKIP_SUFFIX = {".pyc", ".pyo", ".tmp", ".bak", ".log"}
SKIP_NAMES = {".DS_Store", "Thumbs.db", "INSTALL-RECORD.md"}

RESULTS = []


def clean(rel):
    """去掉声明路径的 ./ 前缀；不能用 lstrip('./')，会误删 .mcp.json 开头的点。"""
    return rel[2:] if rel.startswith("./") else rel


def chk(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + ("  -> " + str(detail) if detail and not ok else ""))
    return bool(ok)


def source_files():
    """返回 [(zip 内相对路径, 本地路径)]，按路径排序保证可复现。"""
    out = []
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file():
            continue
        parts = p.relative_to(ROOT).parts
        rel = p.relative_to(ROOT).as_posix()
        if parts[0] in DEV_TOP:
            continue
        if any(x in SKIP_PARTS for x in parts):
            continue
        if p.suffix in SKIP_SUFFIX or p.name in SKIP_NAMES:
            continue
        out.append((rel, p))
    return out


def static_check(meta, files):
    print("== 静态自检 ==")
    name, version = meta.get("name"), meta.get("version")
    rels = {rel for rel, _ in files}
    chk("plugin.json name/version 合法",
        bool(name) and bool(re.fullmatch(r"\d+\.\d+\.\d+", version or "")),
        "%s / %s" % (name, version))
    chk(".mcp.json 授权声明文件存在", ".mcp.json" in rels)
    dep = meta.get("dependencies", {})
    mcp_rel = clean(dep.get("mcpServers") or "")
    chk("dependencies.mcpServers 指向有效文件", mcp_rel in rels, mcp_rel)
    chk("dependencies.connectors 声明 libtv", "libtv" in (dep.get("connectors") or []))

    for rel in meta.get("agents") or []:
        r = clean(rel)
        chk("agent 存在: %s" % r, r in rels)
    skills = meta.get("skills") or []
    missing = [s for s in skills
               if not any(rel.startswith(clean(s) + "/") for rel in rels)]
    chk("skills 声明全部有内容 (共 %d 个)" % len(skills), not missing, missing)
    for s in skills:
        r = clean(s)
        chk("skill 有 SKILL.md: %s" % r, (r + "/SKILL.md") in rels)

    bad = [rel for rel in rels
           if rel.split("/")[0] in DEV_TOP or rel.startswith(("tools/", ".github/", "dist/"))]
    chk("无开发辅助文件混入专家包", not bad, bad[:5])
    chk("CHANGELOG 记录当前版本", ("v" + version) in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
    return not any(not ok for _, ok, _ in RESULTS)


def build(meta, files, out_dir):
    name, version = meta["name"], meta["version"]
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / ("%s-v%s.zip" % (name, version))
    if zip_path.exists():
        zip_path.unlink()
    prefix = name + "/"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for rel, p in files:
            z.write(p, prefix + rel)

    print("\n== 打包 ==")
    print("输出: %s" % zip_path)
    print("文件数: %d  大小: %d bytes" % (len(files), zip_path.stat().st_size))
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        inside = json.loads(z.read(prefix + ".codebuddy-plugin/plugin.json").decode("utf-8"))
        chk("zip 内 plugin.json version 一致", inside.get("version") == version)
        mism = [rel for rel, p in files
                if hashlib.md5(z.read(prefix + rel)).digest()
                != hashlib.md5(p.read_bytes()).digest()]
        chk("zip 与仓库逐文件哈希一致", not mism, mism[:5])
        chk("zip 含隐藏授权文件", prefix + ".mcp.json" in names
            and prefix + ".codebuddy-plugin/plugin.json" in names)
        dirty = [n for n in names if n.startswith((prefix + "tools/", prefix + ".github/", prefix + "dist/"))
                 or n in (prefix + "CONTRIBUTING.md", prefix + ".gitignore")]
        chk("zip 无开发辅助文件", not dirty, dirty[:5])
    return zip_path


def install(meta, files, zip_path):
    """覆盖同步到本机 WorkBuddy 专家目录；只覆盖，不删除目标目录。"""
    print("\n== 本地安装同步 ==")
    home = os.environ.get("WB_EXPERT_HOME")
    if not home:
        home = str(Path.home() / ".workbuddy/plugins/marketplaces/my-experts")
    root = Path(home)
    target = root / "plugins" / meta["name"]
    mp = root / ".codebuddy-plugin" / "marketplace.json"
    if not root.exists():
        print("SKIP 未找到本机专家市场目录: %s" % root)
        return

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    if target.is_dir():
        old = ""
        try:
            old = json.loads((target / ".codebuddy-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
        except Exception:
            pass
        bak = root / "plugins" / "_backup" / ("%s-v%s-%s" % (meta["name"], old or "unknown", stamp))
        shutil.copytree(target, bak)
        print("已备份旧版本 -> %s" % bak)

    for rel, p in files:
        dst = target / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(p.read_bytes())

    extra = sorted(q.relative_to(target).as_posix() for q in target.rglob("*")
                   if q.is_file() and q.relative_to(target).as_posix()
                   not in {rel for rel, _ in files})
    print("目标: %s" % target)
    print("覆盖 %d 文件；旧版残留文件 %d 个（脚本不自动删除）%s"
          % (len(files), len(extra), extra[:6]))

    if mp.is_file():
        d = json.loads(mp.read_text(encoding="utf-8"))
        hit = next((i for i in d.get("plugins", []) if i.get("name") == meta["name"]), None)
        if hit is None:
            d.setdefault("plugins", []).append({
                "name": meta["name"], "source": "./plugins/" + meta["name"],
                "description": meta["description"], "version": meta["version"]})
        else:
            hit["version"] = meta["version"]
            hit["description"] = meta["description"]
        mp.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("注册表已同步到 v%s" % meta["version"])
    else:
        print("SKIP 注册表不存在: %s" % mp)


def main():
    ap = argparse.ArgumentParser(description="WorkBuddy 专家包构建工具")
    ap.add_argument("--out-dir", default="", help="zip 输出目录（默认仓库内 dist/）")
    ap.add_argument("--check", action="store_true", help="只做静态自检，不生成 zip")
    ap.add_argument("--install", action="store_true", help="打包后同步覆盖到本机专家安装目录")
    args = ap.parse_args()

    meta = json.loads(META.read_text(encoding="utf-8"))
    files = source_files()
    if not files:
        print("FAIL 仓库内没有可打包文件")
        return 2
    ok = static_check(meta, files)
    if not ok:
        print("\n静态自检未通过，已停止。")
        return 1
    if args.check:
        print("\n自检通过（--check 模式，未生成文件）。共 %d 个文件待打包。" % len(files))
        return 0

    out_dir = Path(args.out_dir).resolve() if args.out_dir else ROOT / "dist"
    zip_path = build(meta, files, out_dir)
    if args.install:
        install(meta, files, zip_path)

    failed = [n for n, good, _ in RESULTS if not good]
    if failed:
        print("\n构建校验未通过: %s" % failed)
        return 1
    print("\n全部通过：%s" % zip_path.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
