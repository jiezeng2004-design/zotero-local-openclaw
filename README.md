# zotero-local OpenClaw Skill

> Read-only OpenClaw skill for connecting to a local Zotero desktop library through Zotero Local API.


这是一个给 OpenClaw、Codex 及其他支持 OpenAI skill 规范的智能体使用的本地 Zotero 文献助手 skill。它通过 Zotero Local API 读取本机 Zotero 文献库，默认地址：

```text
http://127.0.0.1:23119/api/users/0/...
```

不需要 Zotero Web API Key，不走 Zotero 云端。本版本默认只读。

## 功能

- 检查 Zotero Local API 是否可连接
- 搜索本地 Zotero 文献库
- 查看单条文献详情
- 查看附件、笔记、PDF
- 通过本地 API 导出 PDF 到工作区
- 导出 BibTeX
- 查看收藏夹及收藏夹内文献


## 发布到 GitHub

先在 GitHub 网页端新建一个空仓库，例如 `zotero-local-openclaw`，不要勾选自动生成 README。然后在本目录执行：

Windows PowerShell：

```powershell
.\publish-to-github.ps1 -RepoUrl https://github.com/你的用户名/zotero-local-openclaw.git
```

Linux/macOS：

```bash
bash publish-to-github.sh https://github.com/你的用户名/zotero-local-openclaw.git
```

如果使用 SSH，把地址换成：

```bash
git@github.com:你的用户名/zotero-local-openclaw.git
```

## 安装到所有本机智能体

### Linux/macOS 一键安装

```bash
bash install-unix.sh
```

默认会安装到：

- `~/.openclaw/skills/zotero-local`
- `${CODEX_HOME:-~/.codex}/skills/zotero-local`

### Windows PowerShell 一键安装

```powershell
.\install-windows.ps1
```

默认会安装到：

- `$env:USERPROFILE\.openclaw\skills\zotero-local`
- `${env:CODEX_HOME 或 $env:USERPROFILE\.codex}\skills\zotero-local`

## 手动安装到 OpenClaw

### Windows PowerShell

在解压后的目录外层执行：

```powershell
$src = Resolve-Path .\zotero-local-openclaw
$dest = "$env:USERPROFILE\.openclaw\skills\zotero-local"
New-Item -ItemType Directory -Force $dest | Out-Null
Copy-Item -Path "$src\*" -Destination $dest -Recurse -Force
openclaw skills check
openclaw skills info zotero-local
```

如果你的 `openclaw` 命令不在 PATH，直接使用你安装目录里的 openclaw 命令，或者先确认：

```powershell
where openclaw
```

### Linux/macOS

```bash
mkdir -p ~/.openclaw/skills/zotero-local
cp -R zotero-local-openclaw/* ~/.openclaw/skills/zotero-local/
openclaw skills check
openclaw skills info zotero-local
```

## Codex / OpenAI skill 元数据

本仓库包含 `agents/openai.yaml`，允许支持该元数据的智能体在技能列表中展示并隐式调用该 skill。

## Zotero 设置

1. 打开 Zotero 桌面端。
2. 设置 → 高级 → API。
3. 勾选：`Allow other applications on this computer to communicate with Zotero`。
4. 保持 Zotero 运行。

## 手动测试

```bash
python scripts/zotero_local.py doctor
python scripts/zotero_local.py recent --limit 5
python scripts/zotero_local.py search "drought alfalfa" --limit 10
```

## OpenClaw 中的常见请求

你可以直接对 OpenClaw 说：

- “用 Zotero Local 搜一下 MsCCD4 drought 的文献”
- “检查我的 Zotero 里有没有这篇 DOI”
- “列出毕业论文收藏夹里的文献”
- “把这个 Zotero key 的 BibTeX 导出来”
- “看看这个条目有没有 PDF 附件”

## 注意

本 skill 不直接读 `zotero.sqlite`，也不修改 Zotero 数据库。需要批量导入、写笔记、建收藏夹时，建议另做写入版 skill 或 MCP server。
