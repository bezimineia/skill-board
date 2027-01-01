#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Skill Board builder.

Scans locally installed Trae skills / plugins and renders a static dashboard
(``docs/index.html`` + ``docs/data.json``).

Modes
-----
scan   (default)  rescan the machine, fetch GitHub stars, build everything
--refresh-only    keep the existing inventory in docs/data.json and only refresh
                  GitHub stars + recommendations (used by the scheduled workflow)

Standard library only. Python 3.8+.
"""

import argparse
import datetime
import glob
import json
import os
import platform
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

GITHUB_RE = re.compile(r"https?://github\.com/([^/\s?#]+)/([^/\s?#]+)", re.I)
USER_AGENT = "trae-skill-board/2.0"

SEED_REPOS = [
    ("anthropics/skills", "Anthropic 官方 Agent Skills 示例与规范"),
    ("obra/superpowers", "社区高星 Claude/Agent 技能合集"),
    ("modelcontextprotocol/servers", "MCP 官方参考服务器合集"),
    ("github/github-mcp-server", "GitHub 官方 MCP 服务器"),
    ("microsoft/playwright-mcp", "Playwright 官方 MCP 服务器"),
    ("ChromeDevTools/chrome-devtools-mcp", "Chrome DevTools MCP 服务器"),
    ("punkpeye/awesome-mcp-servers", "MCP 服务器精选清单"),
    ("coderabbitai/codex-plugin", "CodeRabbit AI 代码审查插件"),
]

SEARCH_TOPICS = [
    ("topic:claude-skills", "Claude 技能"),
    ("topic:claude-code-skills", "Claude Code 技能"),
    ("topic:agent-skills", "Agent 技能"),
    ("topic:claude-code-plugin", "Claude Code 插件"),
    ("topic:mcp-server", "MCP 服务器"),
]


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def read_text(path, limit=400000):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read(limit)
    except OSError:
        return ""


def parse_frontmatter(text):
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    data = {}
    for line in text[3:end].splitlines():
        if not line.strip() or line.lstrip().startswith("#") or ":" not in line:
            continue
        key, _, val = line.partition(":")
        key, val = key.strip(), val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
            val = val[1:-1]
        if key and key not in data:
            data[key] = val
    return data


def repo_full_name(url):
    m = GITHUB_RE.search(url or "")
    if not m:
        return None
    name = m.group(2)
    return "{}/{}".format(m.group(1), name[:-4] if name.endswith(".git") else name)


def default_home():
    env = os.environ.get("TRAE_HOME")
    if env:
        return env
    user = os.path.expanduser("~")
    for name in (".trae-cn", ".trae"):
        candidate = os.path.join(user, name)
        if os.path.isdir(candidate):
            return candidate
    return os.path.join(user, ".trae")


class Redactor(object):
    """Turn absolute local paths into `~/...` so the page can be published."""

    def __init__(self, enabled, home, workspace):
        self.enabled = enabled
        self.pairs = []
        if enabled:
            user = os.path.expanduser("~")
            self.pairs = [
                (os.path.abspath(home), "~/" + os.path.basename(os.path.abspath(home))),
                (os.path.abspath(workspace), "~/<project>"),
                (user, "~"),
            ]

    def __call__(self, value):
        if not self.enabled or not value:
            return value
        out = str(value)
        for real, display in self.pairs:
            if real and out.lower().startswith(real.lower()):
                out = display + out[len(real):]
                break
        return out.replace("\\", "/")


# --------------------------------------------------------------------------- #
# scanning
# --------------------------------------------------------------------------- #
def scan_skill_dir(root, kind, source_label, redact, plugin=None, workspace=None):
    items = []
    if not root or not os.path.isdir(root):
        return items
    for name in sorted(os.listdir(root)):
        skill_md = os.path.join(root, name, "SKILL.md")
        if not os.path.isfile(skill_md):
            continue
        fm = parse_frontmatter(read_text(skill_md, 20000))
        repo = repo_full_name(fm.get("repository") or fm.get("homepage") or fm.get("source") or "")
        items.append(
            {
                "name": fm.get("name") or name,
                "description": fm.get("description", ""),
                "description_zh": fm.get("description_zh", ""),
                "kind": kind,
                "source_label": source_label,
                "license": fm.get("license", ""),
                "path": redact(os.path.dirname(skill_md)),
                "repo": repo or (plugin or {}).get("repo"),
                "plugin": (plugin or {}).get("name"),
                "workspace": redact(workspace) if workspace else None,
            }
        )
    return items


def scan_plugins(home, redact):
    base = os.path.join(home, "plugins")
    plugins, skills = [], []
    if not os.path.isdir(base):
        return plugins, skills
    for publisher in sorted(os.listdir(base)):
        pub_dir = os.path.join(base, publisher)
        if not os.path.isdir(pub_dir):
            continue
        for pname in sorted(os.listdir(pub_dir)):
            name_dir = os.path.join(pub_dir, pname)
            if not os.path.isdir(name_dir):
                continue
            for version in sorted(os.listdir(name_dir)):
                vdir = os.path.join(name_dir, version)
                meta_path = os.path.join(vdir, ".trae-plugin", "plugin.json")
                if not os.path.isfile(meta_path):
                    continue
                try:
                    meta = json.loads(read_text(meta_path) or "{}")
                except ValueError:
                    meta = {}
                iface = meta.get("interface") or {}
                author = meta.get("author")
                repo = repo_full_name(meta.get("repository") or meta.get("homepage") or "")
                plugin = {
                    "name": pname,
                    "display_name": iface.get("displayName") or pname,
                    "version": meta.get("version") or version,
                    "publisher": publisher,
                    "description": meta.get("description", ""),
                    "short_description": iface.get("shortDescription", ""),
                    "author": author.get("name", "") if isinstance(author, dict) else str(author or ""),
                    "repository": meta.get("repository", ""),
                    "homepage": meta.get("homepage", ""),
                    "license": meta.get("license", ""),
                    "category": iface.get("category", ""),
                    "keywords": meta.get("keywords", []),
                    "has_mcp": os.path.isfile(os.path.join(vdir, ".mcp.json")),
                    "repo": repo,
                    "path": redact(vdir),
                }
                plugin_skills = scan_skill_dir(
                    os.path.join(vdir, "skills"),
                    "plugin",
                    "插件 · {}".format(plugin["display_name"]),
                    redact,
                    plugin={"name": plugin["display_name"], "repo": repo},
                )
                plugin["skill_count"] = len(plugin_skills)
                plugin["skill_names"] = [s["name"] for s in plugin_skills]
                plugins.append(plugin)
                skills.extend(plugin_skills)
    return plugins, skills


def scan_builtin_scopes(home, redact):
    pattern = os.path.join(home, "builtin", "scopes", "*", "*", "trae", "default", "skills")
    skills = []
    for root in sorted(glob.glob(pattern)):
        skills.extend(scan_skill_dir(root, "builtin-scope", "内置（市场）", redact))
    return skills


def collect(home, workspace, redact):
    skills = []
    skills += scan_skill_dir(os.path.join(home, "skills"), "user", "用户全局", redact)
    skills += scan_skill_dir(
        os.path.join(workspace, ".trae", "skills"), "project", "项目", redact, workspace=workspace
    )
    skills += scan_skill_dir(os.path.join(home, "builtin_skills"), "builtin", "内置", redact)
    skills += scan_builtin_scopes(home, redact)
    plugins, plugin_skills = scan_plugins(home, redact)
    skills += plugin_skills
    skills = [s for s in skills if not s["name"].startswith("_")]
    skills.sort(key=lambda s: (s["kind"], s["name"].lower()))
    plugins.sort(key=lambda p: p["display_name"].lower())
    return skills, plugins


# --------------------------------------------------------------------------- #
# github
# --------------------------------------------------------------------------- #
def gh_json(url, token, timeout):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    if token:
        req.add_header("Authorization", "Bearer {}".format(token))
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def fetch_repo_infos(repos, token, timeout=8, verbose=True):
    info = {}
    for full in repos:
        try:
            d = gh_json("https://api.github.com/repos/{}".format(full), token, timeout)
            info[full] = {
                "stars": d.get("stargazers_count"),
                "html_url": d.get("html_url"),
                "description": d.get("description") or "",
            }
        except Exception as exc:  # rate limit / 404 / offline
            info[full] = None
            if verbose:
                print("  ! {} -> {}".format(full, type(exc).__name__), file=sys.stderr)
    return info


def fetch_search_recommendations(token, per_topic, timeout=12, verbose=True):
    found = {}
    for query, label in SEARCH_TOPICS:
        url = (
            "https://api.github.com/search/repositories?q="
            + urllib.parse.quote(query)
            + "&sort=stars&order=desc&per_page={}".format(per_topic)
        )
        try:
            data = gh_json(url, token, timeout)
        except Exception as exc:
            if verbose:
                print("  ! search {} -> {}".format(query, type(exc).__name__), file=sys.stderr)
            continue
        for it in data.get("items", []):
            fn = it.get("full_name")
            if not fn or fn in found:
                continue
            found[fn] = {
                "full_name": fn,
                "html_url": it.get("html_url"),
                "description": it.get("description") or "",
                "stars": it.get("stargazers_count") or 0,
                "topics": it.get("topics", []),
                "category": label,
            }
    return found


def build_recommendations(token, limit, installed_repos, verbose=True):
    found = fetch_search_recommendations(token, per_topic=10, verbose=verbose)
    seed_infos = fetch_repo_infos([r for r, _ in SEED_REPOS], token, verbose=verbose)
    for full, note in SEED_REPOS:
        info = seed_infos.get(full)
        if info is None and found:
            continue
        cur = found.get(full, {})
        found[full] = {
            "full_name": full,
            "html_url": (info or {}).get("html_url") or cur.get("html_url") or "https://github.com/{}".format(full),
            "description": (info or {}).get("description") or cur.get("description") or note,
            "stars": (info or {}).get("stars") if info else (cur.get("stars") or 0),
            "topics": cur.get("topics", []),
            "category": "精选",
            "curated": True,
        }
    recs = sorted(found.values(), key=lambda r: -(r.get("stars") or 0))[:limit]
    for r in recs:
        r["installed"] = r["full_name"].lower() in installed_repos
    return recs


def apply_stars(payload, star_map):
    for entry in list(payload.get("skills", [])) + list(payload.get("plugins", [])):
        info = star_map.get(entry.get("repo")) if entry.get("repo") else None
        if info:
            entry["stars"] = info.get("stars")
        elif entry.get("repo") not in star_map:
            entry.setdefault("stars", None)
    installed = {e["repo"].lower() for e in list(payload.get("skills", [])) + list(payload.get("plugins", [])) if e.get("repo")}
    payload["stats"]["with_stars"] = sum(
        1 for e in list(payload.get("skills", [])) + list(payload.get("plugins", [])) if e.get("stars") is not None
    )
    return installed


# --------------------------------------------------------------------------- #
# render / io
# --------------------------------------------------------------------------- #
def load_json(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def write_json(path, payload):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    os.replace(tmp, path)


def render(template, payload, out_path):
    blob = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    html = template.replace("__DASHBOARD_DATA__", blob)
    tmp = out_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(html)
    os.replace(tmp, out_path)


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(here)

    parser = argparse.ArgumentParser(description="Build the Skill Board dashboard.")
    parser.add_argument("--home", default=default_home(), help="Trae data home (default: %%USERPROFILE%%/.trae-cn)")
    parser.add_argument("--workspace", default=os.getcwd(), help="Also scan <PATH>/.trae/skills")
    parser.add_argument("--out-dir", default=os.path.join(root, "docs"), help="Output dir for index.html + data.json")
    parser.add_argument("--refresh-only", action="store_true", help="Keep the existing inventory, refresh stars only")
    parser.add_argument("--no-network", action="store_true", help="Skip GitHub; stars and recommendations stay empty")
    parser.add_argument("--token", default=os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "")
    parser.add_argument("--limit", type=int, default=60, help="Max recommendations kept")
    parser.add_argument("--no-redact", action="store_true", help="Keep absolute local paths (do not publish)")
    parser.add_argument("--repo-url", default=os.environ.get("SKILLBOARD_REPO_URL", ""), help="Source repository link")
    args = parser.parse_args(argv)

    home = os.path.abspath(os.path.expanduser(args.home))
    workspace = os.path.abspath(args.workspace)
    out_dir = os.path.abspath(args.out_dir)
    os.makedirs(out_dir, exist_ok=True)
    data_path = os.path.join(out_dir, "data.json")
    html_path = os.path.join(out_dir, "index.html")

    template_path = os.path.join(root, "assets", "template.html")
    template = read_text(template_path, 6_000_000)
    if not template:
        print("ERROR: template not found at {}".format(template_path), file=sys.stderr)
        return 1

    network = not args.no_network
    verbose = network

    if args.refresh_only:
        payload = load_json(data_path)
        if not payload:
            print("ERROR: --refresh-only needs an existing {}".format(data_path), file=sys.stderr)
            return 1
        print("Refresh only: {} skills, {} plugins".format(
            len(payload.get("skills", [])), len(payload.get("plugins", []))))
    else:
        redact = Redactor(not args.no_redact, home, workspace)
        skills, plugins = collect(home, workspace, redact)
        print("Trae home   : {}".format(home))
        print("Workspace   : {}".format(workspace))
        print("Found       : {} skills, {} plugins".format(len(skills), len(plugins)))
        by_kind = {}
        for s in skills:
            by_kind[s["kind"]] = by_kind.get(s["kind"], 0) + 1
        payload = {
            "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "home": redact(home),
            "workspace": redact(workspace),
            "network": network,
            "platform": "{} {}".format(platform.system(), platform.release()),
            "stats": {
                "skills": len(skills),
                "plugins": len(plugins),
                "with_stars": 0,
                "by_kind": by_kind,
                "recommendations": 0,
            },
            "skills": skills,
            "plugins": plugins,
            "recommendations": [],
        }

    if args.repo_url:
        payload["repo"] = args.repo_url
    else:
        payload.pop("repo", None)

    star_map, recommendations = {}, []
    if network:
        print("Fetching GitHub stars ...")
        entries = list(payload.get("skills", [])) + list(payload.get("plugins", []))
        repos = sorted({e["repo"] for e in entries if e.get("repo")})
        star_map = fetch_repo_infos(repos, args.token, verbose=verbose)
        print("Fetching recommendations ...")
        try:
            installed = {r.lower() for r in repos}
            recommendations = build_recommendations(args.token, args.limit, installed, verbose=verbose)
        except Exception as exc:
            print("  ! recommendations failed: {}".format(exc), file=sys.stderr)
    else:
        print("Network disabled (--no-network).")

    apply_stars(payload, star_map)
    if recommendations:
        if args.refresh_only and payload.get("recommendations"):
            # 只刷新时不丢掉本次因限流没取到的旧推荐，按 full_name 合并
            merged = {r.get("full_name"): r for r in payload["recommendations"] if r.get("full_name")}
            for r in recommendations:
                merged[r["full_name"]] = r
            recommendations = sorted(merged.values(), key=lambda r: -(r.get("stars") or 0))[: args.limit]
        payload["recommendations"] = recommendations
    payload.setdefault("stats", {})["recommendations"] = len(payload.get("recommendations", []))
    payload["stars_synced_at"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    write_json(data_path, payload)
    render(template, payload, html_path)

    print("Wrote       : {}".format(data_path))
    print("Wrote       : {}".format(html_path))
    print("Stars found : {}/{}".format(
        payload["stats"].get("with_stars", 0),
        len(payload.get("skills", [])) + len(payload.get("plugins", [])),
    ))
    return 0


if __name__ == "__main__":
    sys.exit(main())
