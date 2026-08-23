#!/usr/bin/env python3
"""產生給 LLM ingest 用的扁平化語料檔。

輸出：
  llms.txt       — 索引（llms.txt 慣例格式）：每頁一行連結＋一句說明
  llms-full.txt  — 全文合併：所有 .md 內容串成單一檔案，附路徑標頭

用法： python3 scripts/build_llms.py
注意：歌詞/ 因版權疑慮永遠排除在外。
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://gilbert83416.github.io/JapaneseLearning"

# 永遠排除的目錄（歌詞為版權內容，不納入語料）
EXCLUDE_DIRS = {"歌詞", ".obsidian", ".git", "scripts", "_layouts", "_site"}

# 索引分組順序
GROUPS = [
    ("總覽", ["README.md"]),
    ("文法", ["文法/N5文法.md", "文法/N4文法.md", "文法/動詞形容詞變化表.md"]),
    ("單字索引", ["單字/單字總表.md", "單字/井上單字.md"]),
    ("單字主題", None),  # None = 其餘全部
]


def iter_md():
    for p in sorted(ROOT.rglob("*.md")):
        rel = p.relative_to(ROOT)
        if any(part in EXCLUDE_DIRS for part in rel.parts):
            continue
        yield rel, p


def clean(s: str) -> str:
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)  # 拆掉 md 連結
    return re.sub(r"[*_`]", "", s).strip()


def summarize(text: str) -> str:
    """優先取敘述句；沒有的話（多為表格頁）改列小節標題，對檢索比較有用。"""
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith(("#", ">", "|", "-", "*", "!", "`", "🔗")):
            continue
        s = clean(s)
        if s and not s.startswith("🔗"):
            return s[:100]

    heads = [clean(m) for m in re.findall(r"^##\s+(.+)$", text, re.M)]
    heads = [h for h in heads if h]
    return ("內容小節：" + "、".join(heads))[:120] if heads else ""


def title_of(text: str, rel: Path) -> str:
    m = re.search(r"^#\s+(.+)$", text, re.M)
    return m.group(1).strip() if m else rel.stem


def main():
    docs = []
    for rel, path in iter_md():
        text = path.read_text(encoding="utf-8")
        docs.append(
            {
                "rel": rel,
                "posix": rel.as_posix(),
                "title": title_of(text, rel),
                "summary": summarize(text),
                "text": text,
            }
        )

    by_path = {d["posix"]: d for d in docs}
    claimed = set()

    # ---------- llms.txt（索引）----------
    out = [
        "# 日文 N5-N4 單字文法 Wiki",
        "",
        "> N5〜N4 日文學習筆記：單字依主題分類（每詞含漢字／假名／羅馬拼音／詞性／中文意思／等級）、",
        "> 文法含助詞與動詞形容詞變化系統，各頁以連結互相關聯。語言為繁體中文＋日文。",
        "",
        f"線上版：{SITE}",
        "",
    ]

    for name, paths in GROUPS:
        if paths is None:
            continue
        out.append(f"## {name}")
        out.append("")
        for p in paths:
            d = by_path.get(p)
            if not d:
                continue
            claimed.add(p)
            desc = f": {d['summary']}" if d["summary"] else ""
            out.append(f"- [{d['title']}]({SITE}/{p.replace('.md', '.html')}){desc}")
        out.append("")

    rest = [d for d in docs if d["posix"] not in claimed]
    if rest:
        out.append("## 單字主題")
        out.append("")
        for d in rest:
            desc = f": {d['summary']}" if d["summary"] else ""
            out.append(
                f"- [{d['title']}]({SITE}/{d['posix'].replace('.md', '.html')}){desc}"
            )
        out.append("")

    (ROOT / "llms.txt").write_text("\n".join(out), encoding="utf-8")

    # ---------- llms-full.txt（全文）----------
    full = [
        "# 日文 N5-N4 單字文法 Wiki — 全文語料",
        "",
        "本檔為整站 Markdown 內容合併，供 LLM ingest／RAG 使用。",
        f"來源：{SITE}",
        f"檔案數：{len(docs)}",
        "",
        "---",
        "",
    ]
    for d in docs:
        full.append(f"<!-- FILE: {d['posix']} -->")
        full.append("")
        full.append(d["text"].rstrip())
        full.append("")
        full.append("---")
        full.append("")

    (ROOT / "llms-full.txt").write_text("\n".join(full), encoding="utf-8")

    print(f"llms.txt      : {len(docs)} 個檔案已索引")
    print(f"llms-full.txt : {len(' '.join(d['text'] for d in docs))} 字元")


if __name__ == "__main__":
    main()
