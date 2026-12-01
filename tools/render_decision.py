"""Render this repository's decision Markdown as a standalone local HTML report."""
import html
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
source = root / "docs/DECISION-2026-12-01.md"


def inline(text):
    text = html.escape(text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return text


lines = source.read_text(encoding="utf8").splitlines()
blocks = []
i = 0
while i < len(lines):
    line = lines[i]
    if not line.strip():
        i += 1
        continue
    if line.startswith("|"):
        rows = []
        while i < len(lines) and lines[i].startswith("|"):
            row = lines[i].strip().strip("|").split("|")
            if not all(re.fullmatch(r"\s*:?-+:?\s*", c) for c in row):
                rows.append(row)
            i += 1
        table = '<div class="table"><table><thead><tr>' + ''.join('<th>'+inline(c.strip())+'</th>' for c in rows[0]) + '</tr></thead><tbody>'
        table += ''.join('<tr>'+''.join('<td>'+inline(c.strip())+'</td>' for c in row)+'</tr>' for row in rows[1:])
        blocks.append(table+'</tbody></table></div>')
        continue
    match = re.match(r"^(#{1,3}) (.*)", line)
    if match:
        level = len(match[1])
        blocks.append(f'<h{level}>'+inline(match[2])+f'</h{level}>')
    elif line.startswith("- "):
        blocks.append('<p class="item">• '+inline(line[2:])+'</p>')
    else:
        blocks.append('<p>'+inline(line)+'</p>')
    i += 1

style = """
body{margin:0;background:#eef2f5;color:#162d3e;font:16px/1.8 'Segoe UI','Microsoft YaHei',sans-serif}
main{max-width:1200px;margin:32px auto;background:white;padding:42px 48px;border-top:8px solid #087f8c;border-radius:10px}
nav{font-size:14px;color:#526975}a{color:#076c8e;text-underline-offset:3px}h1{font-size:32px;line-height:1.45;margin-top:18px}
h2{margin-top:40px;padding-bottom:8px;border-bottom:2px solid #d9e6eb;font-size:24px}h3{font-size:19px;margin-top:28px}
strong{color:#075a68}.table{overflow:auto;margin:24px 0}table{border-collapse:collapse;width:100%;font-size:14px;line-height:1.65}
td,th{border:1px solid #d7e2e8;padding:12px;min-width:85px;vertical-align:top}th{background:#173d50;color:white;text-align:left}
tr:nth-child(even){background:#f3f7f9}.item{padding-left:16px}code{background:#edf3f6;padding:2px 5px;border-radius:3px}
footer{margin-top:40px;color:#586d77;font-size:13px}@media(max-width:700px){main{margin:0;padding:24px 18px}h1{font-size:25px}}
@media print{body{background:white}main{border:0;margin:0;padding:0;max-width:none}h2{break-after:avoid}tr{break-inside:avoid}}
"""
page = '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>DWG→Rhino 研发方向决策报告</title><style>'+style+'</style><main><nav>PRIVATE · 研发决策 / 2026-12-01 · <a href="https://github.com/ISA-AnXiaoYan/DwgModel-RD">GitHub 仓库</a> · <a href="https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues">研发待办</a></nav>'+''.join(blocks)+'<footer>由仓库决策文档生成。建议指标与预算均为提案；当前基线不代表跨项目通用或施工验收。</footer></main></html>'
(root / 'docs/决策报告.html').write_text(page, encoding='utf8')
print('Generated docs/决策报告.html')
