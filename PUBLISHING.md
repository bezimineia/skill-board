# 上架说明：把 Skill Board 发布到技能 / 插件市场

## 一、当前能走的路

说到公开上架，目前 TRAE **没有面向个人开发者的自助提交后台**，公开上架需要人工协助。可用的三条路径：

| 路径 | 适合谁 | 做法 |
|------|--------|------|
| **本地导入** | 自己和团队用 | 把 `.zip` / `.skill` 导入 TRAE，技能立刻可用，但不上市场 |
| **GitHub 公开分发** | 想被更多人用 | 仓库公开 + README 写清安装方式，用户自己 clone 或下载 Release |
| **官方人工上架** | 想出现在插件市场 | 邮件联系 `feedback@mail.trae.cn`，附仓库与打包文件 |

> 插件市场的「技能」页签确实支持安装技能，官方文档也写明可以从插件市场安装技能，但**提交入口没有公开**，走邮件是最直接的渠道。企业合作和插件上架同样需要人工协助。政策会变，提交前建议再确认一次官方文档与社区公告。

## 二、上架前先补齐的材料

- [x] `SKILL.md`（已包含：name、description、何时使用、用法、参数说明）
- [x] 可运行的脚本（`scripts/build.py`，纯标准库）
- [x] `README.md`（含安装、使用、截图位置）
- [x] `LICENSE`（MIT）
- [x] 公开仓库地址
- [ ] 一张页面截图（建议 1440px 宽，放到 `docs/screenshot.png` 并在 README 引用）
- [ ] 30 秒演示 GIF（可选，但审核和用户理解都会快很多）
- [ ] 作者署名与联系方式

## 三、打包

技能导入支持包含 `SKILL.md` 的 `.zip`。在仓库根目录执行：

```powershell
$version = "1.0.0"
$stage = Join-Path $env:TEMP "skill-board-$version"
Remove-Item $stage -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Path $stage | Out-Null

Copy-Item SKILL.md, README.md, LICENSE, scripts, assets -Destination $stage -Recurse
Compress-Archive -Path "$stage\*" -DestinationPath ".\skill-board-$version.zip" -Force
```

产物 `skill-board-1.0.0.zip` 的**根目录**必须直接包含 `SKILL.md`，不要多套一层文件夹。

## 四、申请邮件模板

发送到：`feedback@mail.trae.cn`
主题建议：`【技能上架申请】Skill Board - 本机 skills/插件可视化看板`

```text
您好，

我开发了一个 Trae 技能，希望申请上架到 TRAE 插件市场的「技能」频道，简要信息如下：

【名称】skill-board
【一句话介绍】扫描本机已安装的 Trae skills 与插件，生成可搜索、带 GitHub star 与推荐页的可视化网页。
【仓库】https://github.com/bezimineia/skill-board
【在线演示】https://bezimineia.github.io/skill-board/
【许可证】MIT
【版本】1.0.0
【试用方式】在线演示可直接打开；本地试用见 README 的「快速开始」，一条 python 命令即可生成页面。

【它解决什么问题】
装了越来越多 skill 和插件以后，很难知道自己装了什么、来源是哪个仓库、值不值得留。
这个技能会扫描 ~/.trae-cn 下的 skills、plugins、builtin 目录，生成一张单页看板：
- 三个页签：已安装技能 / 已安装插件 / 推荐项目
- 全字段搜索，按 star、名称、来源排序
- star 数在浏览器端实时刷新，并带本地缓存与快照兜底
- 生成时自动做路径脱敏，可以直接公开

【技术说明】
- 仅使用 Python 3.8+ 标准库，无第三方依赖
- 只读取本机 Trae 安装目录中的 SKILL.md / plugin.json / .mcp.json，不上传任何文件
- 仓库附带每日刷新 star 快照的 GitHub Actions

附件为打包好的 skill-board-1.0.0.zip（根目录含 SKILL.md）。

如果需要补充材料（截图、演示视频、隐私说明），我可以随时提供。
期待您的回复，谢谢！

【署名】bezimineia
【联系邮箱】2950517752@qq.com
【GitHub】https://github.com/bezimineia
```

## 五、被拒或暂无回复时的替代方案

1. **GitHub Release 分发**：打 tag → 上传 zip → README 顶部写"下载最新 zip，解压到 `~/.trae-cn/skills/skill-board/`"
2. **社区发帖**：在 TRAE 官方中文社区分享使用体验，带上仓库链接，往往比等审核更快带来种子用户
3. **做成插件（而非技能）**：如果需要接入第三方服务或自带 MCP Server，可以按 `.trae-plugin/plugin.json` 的结构改成插件形态再申请，审核维度会不同
