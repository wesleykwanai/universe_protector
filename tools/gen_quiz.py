# -*- coding: utf-8 -*-
"""題庫 → 遊戲：把 question-bank/*.xlsx 灌入 index.html 的 QUIZ 題庫。

用法（喺 repo 根目錄）：
    python tools/gen_quiz.py

每次更新題庫：
    1. 換掉 question-bank/ 內對應嘅 xlsx
    2. python tools/gen_quiz.py
    3. git add -A && git commit -m "chore: 更新題庫"
    4. git push
"""
import openpyxl, json, io, re, os, sys

try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(ROOT, 'question-bank')
HTML = os.path.join(ROOT, 'index.html')

# 關卡 id ↔ 題庫檔（一對一，順序固定）
FILES = [
    ('m1',  '題庫_P1.xlsx'),    ('m2',  '題庫_P2.xlsx'),   ('m3',  '題庫_P3.xlsx'),
    ('m4',  '題庫_P4.xlsx'),    ('m5',  '題庫_P5.xlsx'),   ('m6',  '題庫_P6.xlsx'),
    ('m13', '題庫_P1-3.xlsx'),  ('m46', '題庫_P4-6.xlsx'), ('m16', '題庫_P1-6.xlsx'),
]
LET = 'ABCD'
ANCHOR_END = '\n});\n/* \u66ff\u4ee3\u8def\u7dda\u6cbf\u7528\u540c\u4e00\u984c\u5eab */'


def clean(v):
    return '' if v is None else str(v).replace('\u3000', ' ').strip()


def split_w(raw, opts):
    """w[] 逐項辨析 → 4 條 note（只留原因，去掉選項文字同（正解）/（誤解））"""
    txt = clean(raw)
    notes = [''] * 4
    if not txt:
        return notes
    for p in re.split(r'(?=[A-D]\uFF1A)', txt.replace('\r', '')):
        p = p.strip()
        if len(p) < 2 or p[0] not in LET:
            continue
        i = LET.index(p[0])
        body = p[1:].lstrip('\uFF1A:').strip()
        if opts[i] and body.startswith(opts[i]):
            body = body[len(opts[i]):]
        notes[i] = re.sub(r'\uFF08\u6b63\u89e3\uFF09|\uFF08\u8aa4\u89e3\uFF09', '', body).strip()
    return notes


def load(fn):
    wb = openpyxl.load_workbook(os.path.join(BANK, fn), read_only=True, data_only=True)
    rows = list(wb['題目'].iter_rows(values_only=True))
    head = [clean(c) for c in rows[0]]
    out, seen, bad = [], set(), []
    for r in rows[1:]:
        c = dict(zip(head, r))
        q = clean(c.get('題目'))
        if not q:
            continue
        no = clean(c.get('題號')) or q[:12]
        o = [clean(c.get(k)) for k in LET]
        ans = clean(c.get('正確答案'))
        if not ans or ans[0] not in LET:
            bad.append('%s 答案不是 A-D（%r）' % (no, ans)); continue
        ai = LET.index(ans[0])
        if any(x == '' for x in o):
            bad.append('%s A-D 有空格' % no); continue
        atxt = re.sub(r'^[A-D]\s*[\.\uFF0E]\s*', '', ans).strip()
        if atxt and atxt != o[ai]:
            bad.append('%s 答案欄(%r) 對唔上 %s 欄(%r)' % (no, atxt, LET[ai], o[ai])); continue
        if q in seen:
            bad.append('%s 題目重複' % no); continue
        seen.add(q)
        item = {'q': q, 'o': o, 'a': ai, 'e': clean(c.get('解法'))}
        w = split_w(c.get('w[]'), o)
        if any(w):
            item['w'] = w
        out.append(item)
    return out, bad


def main():
    blocks, total, fail = [], 0, 0
    for mid, fn in FILES:
        if not os.path.exists(os.path.join(BANK, fn)):
            print('缺少 %s' % fn); fail += 1; continue
        bank, bad = load(fn)
        total += len(bank)
        print('%-4s %-16s %3d 題  %s' % (mid, fn, len(bank),
              ('⚠ %d 筆: %s' % (len(bad), bad[:3])) if bad else 'OK'))
        fail += len(bad)
        blocks.append('%s: [\n%s\n  ]' % (mid, ',\n'.join(
            '    ' + json.dumps(it, ensure_ascii=False, separators=(',', ':')) for it in bank)))

    if fail:
        print('\n有 %d 個問題，唔寫入。修好再跑。' % fail)
        return 1

    new = 'Object.assign(QUIZ, {\n' + ',\n'.join(blocks) + '\n});'
    html = io.open(HTML, encoding='utf-8').read()
    a = html.index('Object.assign(QUIZ, {')
    b = html.index(ANCHOR_END, a)
    io.open(HTML, 'w', encoding='utf-8').write(html[:a] + new + html[b + len('\n});'):])
    print('\n合計 %d 題 → 已寫入 index.html（%.2f MB）'
          % (total, os.path.getsize(HTML) / 1048576))
    return 0


if __name__ == '__main__':
    sys.exit(main())
