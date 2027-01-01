# Skill Board · 技能与插件可视化看板

把本机已安装的 **Trae skills / 插件** 变成一张能搜索、能看 GitHub star、能看推荐的网页。

纯静态、零依赖：`Python 3.8+` 标准库 + 一个 HTML 文件，扫完就能发布。

## 特性

- **一页看全**：已安装技能、已安装插件、推荐项目三个页签，按 `用户全局 / 项目 / 内置 / 内置（市场）/ 插件` 分类
- **搜索 + 排序**：名称、描述、来源、GitHub 仓库、插件内技能名全字段搜索；按 star / 名称 / 来源排序
- **star 实时刷新**：打开页面就用 `ungh.cc` 拉最新 star（失败回退 GitHub API），带本地缓存与快照兜底
- **推荐页**：按 star 排序的社区项目，自动标注哪些你已经装了
- **可公开**：生成时自动把本机绝对路径脱敏成 `~/...`
- **随时更新**：本地一键同步，或定时 Action 自动刷新

## 快速开始

```powershell
git clone <你的仓库地址> skill-board
cd skill-board
python scripts/build.py
```

然后打开 `docs/index.html`。

默认读取 `~/.trae-cn`（找不到则用 `~/.trae`），需要指定时：

```powershell
python scripts/build.py --home "$env:USERPROFILE\.trae"
```

## 三种「更新」方式

| 场景 | 做法 | 结果 |
|------|------|------|
| 只是想知道最新 star | 直接打开页面 | 浏览器自动实时拉取，6 小时内走缓存 |
| 新装了 / 卸了 skill | `.\scripts\sync.ps1 -Push` | 重新扫描 → 重建页面 → 推送到远端 |
| 什么都不做 | 仓库自带 Action 每天刷新 | star 快照每天自动更新并提交 |

```powershell
.\scripts\sync.ps1                          # 只重建
.\scripts\sync.ps1 -Push -Message "feat: 新增 x 技能"   # 重建 + 提交 + 推送
```

## 发布成网站

### GitHub Pages（推荐，免费）

1. 推到 GitHub 后，进入仓库 `Settings → Pages`
2. `Source` 选 **Deploy from a branch**，分支 `main`，目录 **`/docs`**
3. 等几十秒，访问 `https://<用户名>.github.io/<仓库名>/`

之后每次 `sync.ps1 -Push` 或 Action 提交，页面都会自动更新。

### 任意静态托管

把 `docs/` 目录整个上传即可（Vercel、Netlify、OSS、nginx 都行）。

## 目录结构

```
skill-board/
├── SKILL.md                     # 同时可作为 Trae 技能安装
├── scripts/
│   ├── build.py                 # 扫描 + 拉 star + 渲染
│   └── sync.ps1                 # 一键同步（可 -Push）
├── assets/template.html         # 页面模板
├── docs/                        # 生成产物（发布目录）
│   ├── index.html
│   └── data.json
├── .github/workflows/
│   └── refresh-stars.yml        # 每日刷新 star 快照
├── PUBLISHING.md                # 上架插件市场 / 技能市场说明
└── LICENSE
```

## 作为技能安装

把整个仓库目录复制到 `~/.trae-cn/skills/skill-board/`，之后对 TRAE 说「列一下我装了哪些 skill」就会自动触发。

## 数据来源与隐私

- 只读取本机 Trae 安装目录中的 `SKILL.md`、`plugin.json`、`.mcp.json`，不上传任何文件
- 生成的 `data.json` 里只有技能名、描述、来源、仓库地址和 star 数
- 默认路径脱敏；如需保留绝对路径（仅本地使用）加 `--no-redact`

## 许可

[MIT](LICENSE)
