<#
.SYNOPSIS
    重新扫描本机的 Trae skills / 插件，刷新 GitHub star，重建看板页面。

.EXAMPLE
    .\scripts\sync.ps1
    只重建页面，不提交。

.EXAMPLE
    .\scripts\sync.ps1 -Push -Message "chore: 新增 3 个 skill"
    重建 + git commit + push（推上去后 GitHub Pages 会自动更新）。

.EXAMPLE
    .\scripts\sync.ps1 -Home "$env:USERPROFILE\.trae" -NoNetwork
    指定数据目录、并跳过网络请求。
#>
[CmdletBinding()]
param(
    [switch]$Push,
    [string]$Message,
    [string]$Home,
    [switch]$NoNetwork
)

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$docsDir = Join-Path $repoRoot 'docs'

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw '找不到 python，请先安装 Python 3.8+ 并加入 PATH。'
}

$buildArgs = @((Join-Path $PSScriptRoot 'build.py'), '--out-dir', $docsDir, '--workspace', $repoRoot)
if ($Home) { $buildArgs += @('--home', $Home) }
if ($NoNetwork) { $buildArgs += '--no-network' }

Write-Host '==> 扫描本机 skills / 插件' -ForegroundColor Cyan
& python @buildArgs
if ($LASTEXITCODE -ne 0) { throw "构建失败（exit $LASTEXITCODE）" }

if (-not (Test-Path (Join-Path $repoRoot '.git'))) {
    Write-Host '==> 未检测到 git 仓库，跳过提交。' -ForegroundColor Yellow
    return
}

Push-Location $repoRoot
try {
    $changed = git status --porcelain -- docs
    if (-not $changed) {
        Write-Host '==> 页面内容没有变化，无需提交。' -ForegroundColor DarkGray
        return
    }
    $msg = if ($Message) { $Message } else { 'chore: 同步 skills 快照' }
    git add -- docs
    git commit -m $msg | Out-Host
    if ($Push) {
        git push | Out-Host
        Write-Host '==> 已推送，GitHub Pages 会在几十秒内自动更新。' -ForegroundColor Green
    } else {
        Write-Host '==> 已提交到本地。加 -Push 可推送远端。' -ForegroundColor Green
    }
}
finally {
    Pop-Location
}
