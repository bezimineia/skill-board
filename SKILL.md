---
name: skill-board
description: 扫描本机已安装的 Trae skills 与插件，生成可搜索、带 GitHub star 的可视化看板网页（index.html + data.json），并支持一键同步与静态发布。当用户问"我装了哪些 skill / 插件""把已装的技能可视化""这个 skill 有多少 star""给我推荐一些 skill / MCP"时使用。不负责安装或修改 skill。
license: MIT
---

# Skill Board

把「本机装了哪些 skill / 插件」变成一张能搜索、能看 star、能看推荐的网页。

## 何时使用

- 「我装了哪些 skill / 插件」「列一下我的技能」
- 「把已安装的 skill 可视化」「做成网页」
- 「某个 skill 有多少 star」「推荐一些 skill / MCP 服务器」

## 快速开始

在本 skill 目录下执行：

```powershell
python scripts/build.py
```

产物：

| 文件 | 说明 |
|------|------|
| `docs/index.html` | 看板页面，数据内嵌一份作为首屏兜底 |
| `docs/data.json` | 技能/插件清单 + star 快照，页面运行时会再次拉取 |

打开 `docs/index.html` 即可。

## 常用参数

| 参数 | 作用 |
|------|------|
| `--home PATH` | Trae 数据目录，默认自动识别 `~/.trae-cn` 或 `~/.trae` |
| `--workspace PATH` | 额外扫描 `<PATH>/.trae/skills` 项目技能，默认当前目录 |
| `--out-dir PATH` | 输出目录，默认 `<repo>/docs` |
| `--refresh-only` | 不改清单，只刷新 star 与推荐（适合定时任务） |
| `--no-network` | 完全离线，star 与推荐留空 |
| `--token TOKEN` | GitHub token，默认读 `GITHUB_TOKEN` / `GH_TOKEN`，可解除限流 |
| `--no-redact` | 保留绝对路径。**发布到公网时不要用** |
| `--repo-url URL` | 页脚展示的源码仓库地址 |

## 会扫描哪些位置

| 类型 | 位置 |
|------|------|
| 用户全局 | `<home>/skills/*/SKILL.md` |
| 项目 | `<workspace>/.trae/skills/*/SKILL.md` |
| 内置 | `<home>/builtin_skills/*/SKILL.md` |
| 内置（市场） | `<home>/builtin/scopes/*/*/trae/default/skills/*/SKILL.md` |
| 插件 | `<home>/plugins/<publisher>/<name>/<version>/.trae-plugin/plugin.json` 及其 `skills/` |

插件 `repository` / `homepage`、技能 frontmatter 的 `repository` / `homepage` 会被用来识别 GitHub 仓库，再通过 REST API 拿到真实 star 数。

## 数据刷新机制

三层，互为兜底：

1. **打开页面即刷新**：浏览器用 `ungh.cc` 拉最新 star，失败回退 GitHub REST API，结果写入 `localStorage` 缓存 6 小时。
2. **本地一键同步**：`scripts/sync.ps1` 重新扫描并重建，`-Push` 可顺带 commit + push。
3. **定时兜底**：仓库自带 `.github/workflows/refresh-stars.yml`，每天用 `--refresh-only` 刷新快照并提交。

清单（装了哪些 skill）只能由本地扫描产生，网页本身读不到本机磁盘。

## 注意

- 仅用 Python 3.8+ 标准库，无需安装依赖。
- 默认会做路径脱敏（`~/.trae-cn/...`），可安全公开。
- 未登录的 GitHub API 约 60 次/小时、搜索约 10 次/分钟；触发限流时页面会自动退回快照值。
