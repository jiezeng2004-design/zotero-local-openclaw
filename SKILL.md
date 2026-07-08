---
name: zotero-local
description: Connect to the user's local Zotero desktop library through Zotero Local API at 127.0.0.1:23119 for literature search, citation checking, PDF attachment discovery, and BibTeX export without Zotero Web API keys.
metadata: {"openclaw":{"emoji":"📚","requires":{"bins":["python"]}},"codex":{"requires":{"bins":["python3|python"]}}}
---

# Zotero Local 文献助手

## 适用场景

当用户需要让 OpenClaw 直接读取本机 Zotero 文献库时使用本 skill，例如：

- 搜索 Zotero 本地文献库中的论文、书籍、网页条目
- 根据题名、作者、年份、DOI 查找文献是否已经入库
- 查看某篇文献的 DOI、期刊、年份、作者、摘要和 Zotero key
- 获取某条目的子附件、PDF 附件和本地可访问文件
- 导出单条或多条文献的 BibTeX
- 辅助毕业论文、课程论文、综述的参考文献核查

本版本默认只读，不删除、不修改、不批量导入 Zotero 数据。需要写入、导入 DOI、批量建收藏夹时，先询问用户确认，并优先建议另建写入版 skill 或 MCP server。

## 前置条件

1. Zotero 桌面端必须正在运行。
2. Zotero 7 或更新版本。
3. 在 Zotero 中开启本地通信：
   - Windows/Linux/macOS：Zotero 设置 → 高级 → API
   - 勾选 `Allow other applications on this computer to communicate with Zotero`
4. 本机需要能执行 `python` 或 `python3` 命令（以下示例使用 `python`，如环境只有 Python 3 可改用 `python3`）。
5. 默认本地 API 地址：`http://127.0.0.1:23119/api`

如果用户使用了不同地址，可设置环境变量：

```bash
ZOTERO_LOCAL_BASE=http://127.0.0.1:23119/api
ZOTERO_LOCAL_LIBRARY_TYPE=user
ZOTERO_LOCAL_LIBRARY_ID=0
```

## 安全边界

- 不读取 Zotero 之外的任意用户文件，除非用户明确提供路径并要求读取。
- 不直接访问 Zotero SQLite 数据库，避免破坏本地库。
- 不要求用户提供 Zotero Web API Key。
- 不把文献元数据、PDF 或引用信息上传到外部服务。
- 如果需要下载附件，只保存到用户指定目录或当前工作区的 `zotero_exports/`。
- 发现连接失败时，不猜测文献内容，必须先让用户确认 Zotero 已启动并开启 Local API。

## 常用命令

所有命令都通过随 skill 附带的 Python 脚本执行。OpenClaw 调用时请使用 `{baseDir}` 指向当前 skill 根目录；Codex/其他智能体可使用 skill 安装目录或仓库根目录作为脚本路径。

如果要访问 Zotero 群组库，设置：

```bash
ZOTERO_LOCAL_LIBRARY_TYPE=group
ZOTERO_LOCAL_LIBRARY_ID=123456
```

### 1. 连接诊断

```bash
python "{baseDir}/scripts/zotero_local.py" doctor
```

成功时会显示 Zotero Local API 可访问，并返回最近条目数量/示例条目。

### 2. 查看最近文献

```bash
python "{baseDir}/scripts/zotero_local.py" recent --limit 10
```

### 3. 搜索文献

按题名、作者、年份搜索：

```bash
python "{baseDir}/scripts/zotero_local.py" search "MsCCD4 drought" --limit 10
```

更宽泛搜索：

```bash
python "{baseDir}/scripts/zotero_local.py" search "carotenoid cleavage dioxygenase alfalfa" --qmode everything --limit 20
```

### 4. 查看单条文献详情

```bash
python "{baseDir}/scripts/zotero_local.py" item ABCD1234
```

带参考文献格式输出：

```bash
python "{baseDir}/scripts/zotero_local.py" item ABCD1234 --style gb-t-7714-2015-numeric
```

如果 style 不可用，改用：`apa`、`chicago-note-bibliography`、`vancouver`。

### 5. 查看附件和笔记

```bash
python "{baseDir}/scripts/zotero_local.py" children ABCD1234
```

### 6. 查找 PDF 附件

只列出 PDF 附件：

```bash
python "{baseDir}/scripts/zotero_local.py" pdfs ABCD1234
```

把 PDF 通过 Local API 保存到当前工作区：

```bash
python "{baseDir}/scripts/zotero_local.py" pdfs ABCD1234 --save-dir zotero_exports
```

### 7. 导出 BibTeX

```bash
python "{baseDir}/scripts/zotero_local.py" bibtex ABCD1234
```

多个 key：

```bash
python "{baseDir}/scripts/zotero_local.py" bibtex ABCD1234 EFGH5678 --output references.bib
```

### 8. 查看收藏夹

```bash
python "{baseDir}/scripts/zotero_local.py" collections
```

查看某个收藏夹条目：

```bash
python "{baseDir}/scripts/zotero_local.py" collection-items COLLECTIONKEY --limit 50
```

也可以用收藏夹名称模糊匹配：

```bash
python "{baseDir}/scripts/zotero_local.py" collection-items "毕业论文" --limit 50
```

## 推荐工作流

### 文献核查

1. 先运行 `doctor` 检查 Zotero 是否能连接。
2. 用 `search` 搜索论文题名、DOI、作者或关键词。
3. 找到条目 key 后，用 `item` 输出完整信息。
4. 用 `children` 或 `pdfs` 检查是否有 PDF 附件。
5. 若用户需要核对原文，使用 `pdfs --save-dir zotero_exports` 导出 PDF，再交给可读 PDF 的工具分析。

### 论文参考文献整理

1. 用 `search` 或 `collection-items` 获取目标文献 key。
2. 用 `bibtex` 导出 BibTeX。
3. 对照论文正文引用，报告：已找到、缺失、信息不一致、需要人工确认。
4. 不要自行编造 DOI、期刊名、页码或作者。

## 输出格式要求

搜索结果优先输出为 Markdown 表格：

| key | 年份 | 类型 | 题名 | 作者 | DOI |
|---|---:|---|---|---|---|

单条文献详情输出：

- Zotero key
- 题名
- 作者
- 年份
- 期刊/出版社
- DOI/URL
- 摘要，如有
- 子附件/PDF 状态
- 引用格式或 BibTeX，如用户要求

## 失败处理

如果出现连接失败：

1. 提醒用户打开 Zotero。
2. 检查 Zotero 设置中是否启用本地通信。
3. 检查 `http://127.0.0.1:23119` 端口是否被占用。
4. Windows 下可让用户运行：

```powershell
netstat -ano | findstr 23119
```

如果出现 403：

- 不要使用 Zotero Web API key。
- 本地个人库 API 通常使用 `/api/users/0/...`；群组库使用 `/api/groups/<groupID>/...`。
- 让用户确认不是在浏览器里直接访问受限制接口，而是通过 curl/python/OpenClaw 请求。

如果出现 404：

- 检查路径是否包含库路径：`/api/users/0/items` 或 `/api/groups/<groupID>/items`。
- 不要使用 `/api/items` 或 `/api/user/0/items`。
