#!/usr/bin/env python3
"""
zotero_local.py - Read-only helper for Zotero Local API.

Default endpoint: http://127.0.0.1:23119/api/users/0/...
No Zotero Web API key is required.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import textwrap
import urllib.error
import urllib.parse
import urllib.request
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

DEFAULT_BASE = os.environ.get("ZOTERO_LOCAL_BASE", "http://127.0.0.1:23119/api").rstrip("/")
DEFAULT_LIBRARY_TYPE = os.environ.get("ZOTERO_LOCAL_LIBRARY_TYPE", "user").strip().lower()
DEFAULT_LIBRARY_ID = os.environ.get("ZOTERO_LOCAL_LIBRARY_ID", "0").strip()
USER_AGENT = "openclaw-zotero-local/0.1 (+https://www.zotero.org/)"


class HTMLStripper(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: List[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        if tag in {"br", "p", "div", "li"}:
            self.parts.append("\n")

    def get_data(self) -> str:
        return " ".join("".join(self.parts).split())


def strip_html(value: Any) -> str:
    if value is None:
        return ""
    text = str(value)
    parser = HTMLStripper()
    try:
        parser.feed(text)
        return unescape(parser.get_data()).strip()
    except Exception:
        return re.sub(r"<[^>]+>", "", unescape(text)).strip()


def build_url(path: str, params: Optional[Dict[str, Any]] = None) -> str:
    if not path.startswith("/"):
        path = "/" + path
    query = ""
    if params:
        clean_params = {k: v for k, v in params.items() if v is not None}
        query = "?" + urllib.parse.urlencode(clean_params, doseq=True)
    return DEFAULT_BASE + path + query


def request_bytes(path: str, params: Optional[Dict[str, Any]] = None) -> Tuple[bytes, Dict[str, str], str]:
    url = build_url(path, params)
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Zotero-API-Version": "3",
            "Accept": "application/json, text/plain, */*",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = resp.read()
            headers = {k.lower(): v for k, v in resp.headers.items()}
            final_url = resp.geturl()
            return data, headers, final_url
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code} from Zotero Local API: {body.strip() or e.reason}\nURL: {url}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(
            "无法连接 Zotero Local API。请确认 Zotero 已启动，并在 设置 → 高级 → API 中开启 "
            "'Allow other applications on this computer to communicate with Zotero'.\n"
            f"URL: {url}\nDetail: {e}"
        ) from e


def api_json(path: str, params: Optional[Dict[str, Any]] = None) -> Any:
    data, headers, url = request_bytes(path, params)
    try:
        return json.loads(data.decode("utf-8"))
    except json.JSONDecodeError as e:
        preview = data[:500].decode("utf-8", errors="replace")
        raise RuntimeError(f"Zotero 返回的不是 JSON。URL: {url}\nContent-Type: {headers.get('content-type')}\nPreview: {preview}") from e


def lib_path(path: str) -> str:
    path = path.lstrip("/")
    if DEFAULT_LIBRARY_TYPE in {"group", "groups"}:
        return f"/groups/{DEFAULT_LIBRARY_ID}/{path}"
    return f"/users/{DEFAULT_LIBRARY_ID}/{path}"


def library_label() -> str:
    prefix = "groups" if DEFAULT_LIBRARY_TYPE in {"group", "groups"} else "users"
    return f"/{prefix}/{DEFAULT_LIBRARY_ID}/..."


def creators_to_text(creators: Iterable[Dict[str, Any]], limit: int = 5) -> str:
    names: List[str] = []
    for creator in creators or []:
        if creator.get("name"):
            names.append(str(creator["name"]))
        else:
            first = creator.get("firstName", "") or ""
            last = creator.get("lastName", "") or ""
            full = (first + " " + last).strip()
            if full:
                names.append(full)
    if len(names) > limit:
        return ", ".join(names[:limit]) + " 等"
    return ", ".join(names)


def get_year(data: Dict[str, Any]) -> str:
    date = str(data.get("date") or "")
    m = re.search(r"(19|20)\d{2}", date)
    return m.group(0) if m else ""


def first_nonempty(data: Dict[str, Any], fields: Iterable[str]) -> str:
    for field in fields:
        val = data.get(field)
        if val:
            return str(val)
    return ""


def summarize_item(obj: Dict[str, Any]) -> Dict[str, str]:
    data = obj.get("data", obj)
    key = data.get("key") or obj.get("key") or ""
    return {
        "key": str(key),
        "year": get_year(data),
        "type": str(data.get("itemType") or ""),
        "title": str(data.get("title") or "").replace("\n", " ").strip(),
        "authors": creators_to_text(data.get("creators", [])),
        "doi": str(data.get("DOI") or data.get("doi") or ""),
        "url": str(data.get("url") or ""),
    }


def print_table(rows: List[Dict[str, str]], fields: List[str]) -> None:
    if not rows:
        print("未找到结果。")
        return
    labels = {
        "key": "key",
        "year": "年份",
        "type": "类型",
        "title": "题名",
        "authors": "作者",
        "doi": "DOI",
        "url": "URL",
        "collection": "收藏夹",
        "parent": "父条目",
        "contentType": "文件类型",
    }
    print("| " + " | ".join(labels.get(f, f) for f in fields) + " |")
    print("|" + "|".join(["---"] * len(fields)) + "|")
    for row in rows:
        values = []
        for f in fields:
            v = str(row.get(f, "") or "")
            v = v.replace("|", "\\|").replace("\n", " ")
            if len(v) > 140:
                v = v[:137] + "..."
            values.append(v)
        print("| " + " | ".join(values) + " |")


def is_top_level_regular(obj: Dict[str, Any]) -> bool:
    data = obj.get("data", obj)
    item_type = data.get("itemType")
    return item_type not in {"attachment", "note", "annotation"} and not data.get("parentItem")


def command_doctor(args: argparse.Namespace) -> None:
    print(f"Zotero Local API base: {DEFAULT_BASE}")
    print(f"Library path: {library_label()}")
    data = api_json(lib_path("items"), {"limit": 3, "sort": "dateModified", "direction": "desc", "format": "json", "include": "data"})
    print("连接成功：Zotero Local API 可访问。")
    if isinstance(data, list):
        print(f"示例返回条目数：{len(data)}")
        rows = [summarize_item(x) for x in data if is_top_level_regular(x)]
        if rows:
            print_table(rows, ["key", "year", "type", "title", "authors", "doi"])
        else:
            print("最近返回中没有顶层普通文献条目，可能最近修改的是附件/笔记。")
    else:
        print(json.dumps(data, ensure_ascii=False, indent=2))


def command_recent(args: argparse.Namespace) -> None:
    raw = api_json(lib_path("items"), {
        "limit": max(args.limit * 3, args.limit),
        "sort": args.sort,
        "direction": args.direction,
        "format": "json",
        "include": "data",
    })
    rows = []
    for obj in raw if isinstance(raw, list) else []:
        if args.all or is_top_level_regular(obj):
            rows.append(summarize_item(obj))
        if len(rows) >= args.limit:
            break
    print_table(rows, ["key", "year", "type", "title", "authors", "doi"])


def command_search(args: argparse.Namespace) -> None:
    raw = api_json(lib_path("items"), {
        "q": args.query,
        "qmode": args.qmode,
        "limit": max(args.limit * 3, args.limit),
        "sort": args.sort,
        "direction": args.direction,
        "format": "json",
        "include": "data",
    })
    rows = []
    for obj in raw if isinstance(raw, list) else []:
        if args.all or is_top_level_regular(obj):
            rows.append(summarize_item(obj))
        if len(rows) >= args.limit:
            break
    print_table(rows, ["key", "year", "type", "title", "authors", "doi"])


def command_item(args: argparse.Namespace) -> None:
    include = "data,bib,citation" if args.style else "data"
    params = {"format": "json", "include": include}
    if args.style:
        params["style"] = args.style
    obj = api_json(lib_path(f"items/{args.key}"), params)
    data = obj.get("data", obj)
    summary = summarize_item(obj)
    print(f"# {summary['title'] or args.key}\n")
    print(f"- Zotero key: `{summary['key']}`")
    print(f"- 类型: {summary['type']}")
    print(f"- 年份: {summary['year']}")
    print(f"- 作者: {summary['authors']}")
    container = first_nonempty(data, ["publicationTitle", "bookTitle", "conferenceName", "publisher", "university"])
    if container:
        print(f"- 来源: {container}")
    if data.get("volume") or data.get("issue") or data.get("pages"):
        print(f"- 卷/期/页: {data.get('volume','')}({data.get('issue','')}): {data.get('pages','')}")
    if data.get("DOI"):
        print(f"- DOI: {data['DOI']}")
    if data.get("url"):
        print(f"- URL: {data['url']}")
    if data.get("abstractNote"):
        abstract = str(data["abstractNote"]).strip().replace("\n", " ")
        if len(abstract) > 1200:
            abstract = abstract[:1197] + "..."
        print(f"- 摘要: {abstract}")
    if obj.get("bib"):
        print("\n## Bibliography\n")
        print(strip_html(obj.get("bib")))
    if obj.get("citation"):
        print("\n## Citation\n")
        print(strip_html(obj.get("citation")))


def command_children(args: argparse.Namespace) -> None:
    raw = api_json(lib_path(f"items/{args.key}/children"), {"format": "json", "include": "data", "limit": args.limit})
    rows = []
    for obj in raw if isinstance(raw, list) else []:
        data = obj.get("data", obj)
        rows.append({
            "key": str(data.get("key") or obj.get("key") or ""),
            "type": str(data.get("itemType") or ""),
            "title": str(data.get("title") or data.get("note") or "").replace("\n", " ").strip(),
            "contentType": str(data.get("contentType") or ""),
            "parent": str(data.get("parentItem") or ""),
        })
    print_table(rows, ["key", "type", "title", "contentType", "parent"])


def safe_filename(name: str, suffix: str = ".pdf") -> str:
    name = re.sub(r"[\\/:*?\"<>|]+", "_", name).strip()
    name = re.sub(r"\s+", " ", name)
    if not name:
        name = "zotero_attachment"
    if len(name) > 120:
        name = name[:120].rstrip()
    if not name.lower().endswith(suffix.lower()):
        name += suffix
    return name


def download_attachment(attachment_key: str, title: str, save_dir: Path) -> Path:
    save_dir.mkdir(parents=True, exist_ok=True)
    data, headers, final_url = request_bytes(lib_path(f"items/{attachment_key}/file"))
    filename = safe_filename(title or attachment_key, ".pdf")
    cd = headers.get("content-disposition", "")
    m = re.search(r'filename="?([^";]+)', cd)
    if m:
        filename = safe_filename(urllib.parse.unquote(m.group(1)), ".pdf")
    out = save_dir / filename
    if out.exists():
        stem, suffix = out.stem, out.suffix
        i = 2
        while (save_dir / f"{stem}_{i}{suffix}").exists():
            i += 1
        out = save_dir / f"{stem}_{i}{suffix}"
    out.write_bytes(data)
    return out


def command_pdfs(args: argparse.Namespace) -> None:
    raw = api_json(lib_path(f"items/{args.key}/children"), {"format": "json", "include": "data", "limit": 100})
    rows = []
    saved: List[str] = []
    for obj in raw if isinstance(raw, list) else []:
        data = obj.get("data", obj)
        item_type = data.get("itemType")
        content_type = data.get("contentType") or ""
        title = str(data.get("title") or data.get("filename") or data.get("path") or "")
        is_pdf = item_type == "attachment" and ("pdf" in str(content_type).lower() or title.lower().endswith(".pdf"))
        if not is_pdf:
            continue
        key = str(data.get("key") or obj.get("key") or "")
        row = {
            "key": key,
            "type": str(item_type or ""),
            "title": title,
            "contentType": str(content_type),
            "url": build_url(lib_path(f"items/{key}/file")),
        }
        rows.append(row)
        if args.save_dir:
            try:
                out = download_attachment(key, title or key, Path(args.save_dir))
                saved.append(str(out))
            except Exception as e:
                saved.append(f"保存 {key} 失败：{e}")
    print_table(rows, ["key", "type", "title", "contentType", "url"])
    if args.save_dir:
        print("\n## 保存结果\n")
        for item in saved:
            print(f"- {item}")


def command_bibtex(args: argparse.Namespace) -> None:
    chunks: List[str] = []
    for key in args.keys:
        try:
            data, headers, url = request_bytes(lib_path(f"items/{key}"), {"format": "bibtex"})
            text = data.decode("utf-8", errors="replace").strip()
            chunks.append(text)
        except Exception as e:
            chunks.append(f"% Failed to export {key}: {e}")
    output = "\n\n".join(chunks).strip() + "\n"
    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
        print(f"已保存 BibTeX：{args.output}")
    else:
        print(output)


def command_collections(args: argparse.Namespace) -> None:
    raw = api_json(lib_path("collections"), {"format": "json", "limit": args.limit, "sort": "title"})
    rows = []
    for obj in raw if isinstance(raw, list) else []:
        data = obj.get("data", obj)
        rows.append({
            "key": str(data.get("key") or obj.get("key") or ""),
            "collection": str(data.get("name") or ""),
            "parent": str(data.get("parentCollection") or ""),
        })
    print_table(rows, ["key", "collection", "parent"])


def resolve_collection(query_or_key: str) -> str:
    if re.fullmatch(r"[A-Z0-9]{8}", query_or_key, flags=re.I):
        return query_or_key
    raw = api_json(lib_path("collections"), {"format": "json", "limit": 1000})
    matches = []
    needle = query_or_key.lower()
    for obj in raw if isinstance(raw, list) else []:
        data = obj.get("data", obj)
        name = str(data.get("name") or "")
        if needle in name.lower():
            matches.append((str(data.get("key") or obj.get("key") or ""), name))
    if not matches:
        raise RuntimeError(f"未找到收藏夹：{query_or_key}")
    if len(matches) > 1:
        print("找到多个收藏夹，使用第一个。匹配项：", file=sys.stderr)
        for key, name in matches[:10]:
            print(f"- {key}: {name}", file=sys.stderr)
    return matches[0][0]


def command_collection_items(args: argparse.Namespace) -> None:
    collection_key = resolve_collection(args.collection)
    raw = api_json(lib_path(f"collections/{collection_key}/items"), {
        "limit": max(args.limit * 3, args.limit),
        "sort": args.sort,
        "direction": args.direction,
        "format": "json",
        "include": "data",
    })
    rows = []
    for obj in raw if isinstance(raw, list) else []:
        if args.all or is_top_level_regular(obj):
            rows.append(summarize_item(obj))
        if len(rows) >= args.limit:
            break
    print(f"收藏夹 key: `{collection_key}`\n")
    print_table(rows, ["key", "year", "type", "title", "authors", "doi"])


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Read-only Zotero Local API helper for OpenClaw skills.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent(
            """
            Examples:
              python scripts/zotero_local.py doctor
              python scripts/zotero_local.py search "MsCCD4 drought" --limit 10
              python scripts/zotero_local.py item ABCD1234 --style gb-t-7714-2015-numeric
              python scripts/zotero_local.py pdfs ABCD1234 --save-dir zotero_exports
            """
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("doctor", help="Check Zotero Local API connectivity")
    p.set_defaults(func=command_doctor)

    p = sub.add_parser("recent", help="Show recently modified Zotero items")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--sort", default="dateModified")
    p.add_argument("--direction", default="desc", choices=["asc", "desc"])
    p.add_argument("--all", action="store_true", help="Include attachments, notes, annotations")
    p.set_defaults(func=command_recent)

    p = sub.add_parser("search", help="Search Zotero items")
    p.add_argument("query")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--qmode", default="titleCreatorYear", choices=["titleCreatorYear", "everything"])
    p.add_argument("--sort", default="dateModified")
    p.add_argument("--direction", default="desc", choices=["asc", "desc"])
    p.add_argument("--all", action="store_true", help="Include attachments, notes, annotations")
    p.set_defaults(func=command_search)

    p = sub.add_parser("item", help="Show one Zotero item by key")
    p.add_argument("key")
    p.add_argument("--style", default=None, help="CSL style, e.g. apa, vancouver, gb-t-7714-2015-numeric")
    p.set_defaults(func=command_item)

    p = sub.add_parser("children", help="List child attachments/notes for an item")
    p.add_argument("key")
    p.add_argument("--limit", type=int, default=100)
    p.set_defaults(func=command_children)

    p = sub.add_parser("pdfs", help="List or save PDF attachments for an item")
    p.add_argument("key")
    p.add_argument("--save-dir", default=None)
    p.set_defaults(func=command_pdfs)

    p = sub.add_parser("bibtex", help="Export BibTeX for one or more item keys")
    p.add_argument("keys", nargs="+")
    p.add_argument("--output", "-o", default=None)
    p.set_defaults(func=command_bibtex)

    p = sub.add_parser("collections", help="List Zotero collections")
    p.add_argument("--limit", type=int, default=200)
    p.set_defaults(func=command_collections)

    p = sub.add_parser("collection-items", help="List items in a collection by key or fuzzy name")
    p.add_argument("collection")
    p.add_argument("--limit", type=int, default=50)
    p.add_argument("--sort", default="dateModified")
    p.add_argument("--direction", default="desc", choices=["asc", "desc"])
    p.add_argument("--all", action="store_true")
    p.set_defaults(func=command_collection_items)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.func(args)
        return 0
    except Exception as e:
        print(f"错误：{e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
