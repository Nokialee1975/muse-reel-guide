from pathlib import Path

text = Path(__file__).resolve().parents[1].joinpath("SKILL.md").read_text(encoding="utf-8")

checks = [
    ("frontmatter name", "name: doc_coauthoring" in text),
    ("stage 1", "文脈集め" in text and "Context Gathering" in text),
    ("stage 2", "構成と推敲" in text and "Refinement & Structure" in text),
    ("stage 3", "読者テスト" in text and "Reader Testing" in text),
    ("source url", "https://github.com/anthropics/skills/blob/main/skills/doc-coauthoring/SKILL.md" in text),
    ("one question at a time priority", "一問一答" in text),
    ("scenario first", "シナリオ" in text),
    ("fact source table", "出典表" in text),
    ("no posting without instruction", "明示指示" in text),
    ("new filename for revisions", "_v2" in text),
    ("no external code execution", "外部取得コードは実行しない" in text),
    ("license note", "LICENSE.txt" in text),
]

failed = [name for name, ok in checks if not ok]
for name, ok in checks:
    print(("PASS" if ok else "FAIL"), name)
raise SystemExit(1 if failed else 0)
