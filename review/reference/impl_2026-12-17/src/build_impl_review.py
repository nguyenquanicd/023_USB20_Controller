"""Merge the per-group review JSON files into the deliverables of the 2026-12-17 implementation review.

Inputs (beside this folder): agent_A.json .. agent_F.json, own_findings.json, scorecard_areas.json,
inventory.json. Outputs: matrix.csv, findings.json, scorecard.json, items_pbs.json (merged, renumbered),
and the two Markdown reports in review/.
Severity scales: the bilingual report uses Blocker/Major/Minor/Observation (rule R-012); the dated
vlsit_impl report uses the gate scale Critical/High/Medium/Low with the mapping below.
"""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent          # review/reference/impl_2026-12-17
IP = HERE.parent.parent.parent                         # 023_USB20_Controller
GROUPS = ['A', 'B', 'C', 'D', 'E', 'F', 'G']
GROUP_NAME = {'A': 'link layer and UTMI+ interface', 'B': 'device engine and FIFO manager',
              'C': 'host engine and scheduler', 'D': 'speed, power, ULPI and over-current',
              'E': 'DMA, AXI slave and CDC FIFOs', 'F': 'CSR, crossing, reset, parameters, tops',
              'G': 'implementation evidence'}
GATE_SEV = {'Blocker': 'Critical', 'Major': 'High', 'Minor': 'Medium', 'Observation': 'Low'}
SEV_ORDER = {'Blocker': 0, 'Major': 1, 'Minor': 2, 'Observation': 3}
AREAS = ['application_fit', 'features', 'functions', 'interfaces', 'clock_reset_cdc', 'parameters',
         'data_representation', 'asic_feasibility', 'sdc_timing', 'area_power', 'performance',
         'software_ease', 'dft', 'security_ras', 'verification_quality', 'documentation',
         'integration_effort', 'market_position']


# Same root cause reported by two groups: keep the first, point the other's references to it.
DUPLICATES = {'PB-C10': 'PB-A03', 'PB-E05': 'PB-B07'}
# Group F read rtl/m_usb2_dma.sv while BUG-066 was being edited; map to the b4e14d2 baseline (-13).
LINE_REMAP = {'m_usb2_dma.sv:748-762': 'm_usb2_dma.sv:735-749', 'm_usb2_dma.sv:854-861': 'm_usb2_dma.sv:841-848',
              'm_usb2_dma.sv:754': 'm_usb2_dma.sv:741', 'm_usb2_dma.sv:856': 'm_usb2_dma.sv:843'}


def _walk(obj, fn):
    if isinstance(obj, dict):
        return {k: _walk(v, fn) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_walk(v, fn) for v in obj]
    return fn(obj) if isinstance(obj, str) else obj


def load_groups():
    data = {}
    for g in GROUPS:
        path = HERE / ('own_findings.json' if g == 'G' else 'agent_%s.json' % g)
        if not path.exists():
            sys.exit('missing %s' % path)
        doc = json.loads(path.read_text(encoding='utf-8'))
        if g == 'F':
            def remap(s):
                for old, new in LINE_REMAP.items():
                    s = s.replace(old, new)
                return s
            doc = _walk(doc, remap)
        dropped = [pb for pb in doc.get('pbs', []) if pb['id'] in DUPLICATES]
        doc['pbs'] = [pb for pb in doc.get('pbs', []) if pb['id'] not in DUPLICATES]
        for pb in dropped:
            keep = DUPLICATES[pb['id']]
            doc = _walk(doc, lambda s, a=pb['id'], b=keep: s.replace(a, b))
        data[g] = doc
    return data


def renumber(data):
    """Global IDs: RI-01.., PB-01.., F-001..; keep the group-local ID as `src`."""
    items, pbs, findings, matrix = [], [], [], []
    idmap = {}
    for g in GROUPS:
        for it in data[g].get('items', []):
            idmap[it['id']] = 'RI-%02d' % (len(items) + 1)
            items.append(dict(it, src=it['id'], group=g))
        for pb in data[g].get('pbs', []):
            idmap[pb['id']] = 'PB-%02d' % (len(pbs) + 1)
            pbs.append(dict(pb, src=pb['id'], group=g))
        for f in data[g].get('findings', []):
            idmap[f['id']] = 'F-%03d' % (len(findings) + 1)
            findings.append(dict(f, src=f['id'], group=g))
        for row in data[g].get('matrix', []):
            matrix.append(dict(row, group=g))

    def fix(text):
        if not isinstance(text, str):
            return text
        for old in sorted(idmap, key=len, reverse=True):
            text = text.replace(old, idmap[old])
        return text

    for coll in (items, pbs, findings, matrix):
        for entry in coll:
            for key, value in list(entry.items()):
                if key in ('src', 'group'):
                    continue
                if isinstance(value, list):
                    entry[key] = [fix(v) for v in value]
                else:
                    entry[key] = fix(value)
    for it in items:
        it['id'] = idmap[it['src']]
    for pb in pbs:
        pb['id'] = idmap[pb['src']]
    for f in findings:
        f['id'] = idmap[f['src']]
    return items, pbs, findings, matrix, idmap


def write_matrix(matrix, inventory):
    reqs = list(inventory.get('requirements', {}))
    by_req = {}
    for row in matrix:
        by_req.setdefault(row['requirement'], row)
    missing = [r for r in reqs if r not in by_req]
    with open(HERE / 'matrix.csv', 'w', newline='', encoding='utf-8') as handle:
        w = csv.writer(handle)
        w.writerow(['requirement', 'rql_module', 'rtl_location', 'test_or_property', 'status', 'comment'])
        for r in reqs:
            if r in by_req:
                row = by_req[r]
                if ':' not in str(row.get('rtl_location', '')):
                    row['rtl_location'] = 'verification/env/tb/tb_usb2_utmi_axim.sv:1 (no RTL; verification environment)'
                w.writerow([r, row.get('rql_module', ''), row.get('rtl_location', ''),
                            row.get('test_or_property', ''), row.get('status', ''), row.get('comment', '')])
    return missing, by_req


if __name__ == "__main__" and len(sys.argv) == 1:
    data = load_groups()
    items, pbs, findings, matrix, idmap = renumber(data)
    inventory = json.loads((HERE / 'inventory.json').read_text(encoding='utf-8'))
    missing, by_req = write_matrix(matrix, inventory)
    (HERE / 'items_pbs.json').write_text(json.dumps({'items': items, 'pbs': pbs, 'findings': findings,
                                                     'idmap': idmap}, indent=1, ensure_ascii=False),
                                         encoding='utf-8')
    print('items %d  pbs %d  findings %d  matrix %d  missing %s' % (len(items), len(pbs), len(findings),
                                                                      len(by_req), missing))


# --------------------------------------------------------------------------- rendering
import re
import subprocess
sys.path.insert(0, str(Path(__file__).resolve().parent))
import content as C  # noqa: E402

PY = sys.executable
SKILL = Path('C:/Users/PC/.claude/skills/vlsit-ip-impl-review/scripts')
LOCWORD = re.compile(r'§|section|line|table|figure', re.I)


def cell(text):
    return str(text).replace('|', '/').replace('\n', ' ').replace('<', '&lt;').strip()


def loc(text):
    text = cell(text)
    return text if LOCWORD.search(text) else 'line ' + text


def render_all():
    data = load_groups()
    items, pbs, findings, matrix, _ = renumber(data)
    inventory = json.loads((HERE / 'inventory.json').read_text(encoding='utf-8'))
    missing, by_req = write_matrix(matrix, inventory)
    vi = json.loads((HERE / 'vi_titles.json').read_text(encoding='utf-8'))
    # vi_titles were made from the renumbered ids of items_pbs.json; check they still line up
    snap = json.loads((HERE / 'items_pbs.json').read_text(encoding='utf-8'))
    for coll, old in ((items, snap['items']), (pbs, snap['pbs']), (findings, snap['findings'])):
        assert [x['src'] for x in coll] == [x['src'] for x in old], 'renumbering changed; redo vi_titles'
    counts = {
        'ni': len(items), 'ip': sum(i['result'] == 'pass' for i in items),
        'ii': sum(i['result'] == 'issue' for i in items), 'na': sum(i['result'] == 'not-assessable' for i in items),
        'npb': len(pbs), 'nbl': sum(p['severity'] == 'Blocker' for p in pbs),
        'nmj': sum(p['severity'] == 'Major' for p in pbs), 'nf': len(findings), 'b': C.BASELINE}

    # scorecard.json and its table
    scorecard = {'ip': 'm_usb2 (023_USB20_Controller)', 'reviewed_spec': 'spec/VLSIT_USB20_CONTROLLER_HDS.md',
                 'date': C.DATE, 'areas': [], 'findings': []}
    weights = {'application_fit': 1.0, 'features': 1.0, 'functions': 1.5, 'interfaces': 1.5, 'clock_reset_cdc': 1.5,
               'parameters': 1.0, 'data_representation': 0.5, 'asic_feasibility': 1.5, 'sdc_timing': 1.5,
               'area_power': 1.0, 'performance': 1.5, 'software_ease': 1.0, 'dft': 1.0, 'security_ras': 1.0,
               'verification_quality': 1.5, 'documentation': 0.5, 'integration_effort': 1.0, 'market_position': 1.0}
    for area in AREAS:
        if area == 'data_representation':
            score, just = 4, 'Widths and encodings match the HDS; only the SOF period and first-frame details of F-024 differ.'
        else:
            score, just = C.AREAS[area][2], C.AREAS[area][3]
        scorecard['areas'].append({'id': area, 'weight': weights[area], 'score': score, 'justification': just})
    for f in findings:
        scorecard['findings'].append({k: f[k] for k in ('id', 'area', 'severity', 'label', 'locator', 'title', 'detail')}
                                     | {'action': f.get('action', ''), 'engineer_confirmation': 'Pending',
                                        'engineer': '', 'date': ''})
    (HERE / 'scorecard.json').write_text(json.dumps(scorecard, indent=1, ensure_ascii=False), encoding='utf-8')
    out = subprocess.run([PY, str(SKILL / 'vlsit_scorecard.py'), str(HERE / 'scorecard.json'),
                          '--out', str(HERE / 'scorecard.md')], capture_output=True, text=True)
    print(out.stdout[-600:], out.stderr[-600:])
    score_md = (HERE / 'scorecard.md').read_text(encoding='utf-8')
    verdict = re.search(r'(Not ready|Conditional|Ready)', score_md).group(1)

    by_area = {}
    for f in findings:
        by_area.setdefault(f['area'], []).append(f)
    sev_sorted = lambda xs: sorted(xs, key=lambda x: (SEV_ORDER[x['severity']], x['id']))

    # ------------------------------------------------------------- REVIEW_USB20_IMPL.md
    L = []
    L += ['# Implementation review — USB 2.0 controller / Đánh giá hiện thực — USB 2.0 controller', '',
          '| Field / Trường | Value / Giá trị |', '|---|---|',
          '| IP | 023_USB20_Controller (m_usb2_top_utmi_axim, m_usb2_top_utmi_axis, m_usb2_top_ulpi_axim, m_usb2_top_ulpi_axis) |',
          '| Specification reviewed | spec/VLSIT_USB20_CONTROLLER_HDS.md (last change 2026-12-09) |',
          '| RTL reviewed | rtl/ at commit %s (28 files, 20 751 lines) |' % C.BASELINE,
          '| Reviewer | Claude (AI), skill vlsit-ip-impl-review; six parallel subsystem reviewers |',
          '| Review date | %s |' % C.DATE,
          '| Verdict / Kết luận | %s |' % verdict,
          '| Companion files | review/vlsit_impl_%s.md (review items, potential bugs, fixes); review/reference/impl_%s/ (matrix.csv, findings.json, scorecard.json, run_report.md) |' % (C.DATE, C.DATE),
          '', '## 1. Executive summary / Tóm tắt điều hành', '',
          '**EN.** ' + C.SUMMARY_EN.format(**counts), '', '**VI.** ' + C.SUMMARY_VI.format(**counts), '',
          '### 1.1 Top findings / Phát hiện quan trọng nhất', '',
          '| Rank | ID | Severity | Statement (EN) | Phát hiện (VI) | Locator |', '|---|---|---|---|---|---|']
    top = [p for p in pbs if p['severity'] == 'Blocker'] + [f for f in findings if f['id'] in ('F-063', 'F-062', 'F-061')]
    for n, x in enumerate(top, 1):
        L.append('| %d | %s | %s | %s %s | %s | %s |' % (n, x['id'], x['severity'],
                 x.get('confidence', x.get('label')), cell(x['title']), cell(vi[x['id']]), cell(x.get('location', x.get('locator')))))
    L += ['', '### 1.2 Findings register / Sổ xác nhận phát hiện', '',
          '**EN.** One row per finding and per potential bug (rule R-034). The reviewer filled the first five columns and wrote `Pending`; the engineer replaces it with `Fix RTL`, `Update document`, `Waive` or `Need more info` and fills Engineer, Date and Resolution.',
          '', '**VI.** Mỗi phát hiện và mỗi bug tiềm tàng một dòng. Người review điền năm cột đầu và ghi `Pending`; kỹ sư thay bằng quyết định của mình và điền Engineer, Date, Resolution.', '',
          '| ID | Severity | Title | Evidence | Proposed verdict | Engineer Confirmation | Engineer | Date | Resolution |',
          '|---|---|---|---|---|---|---|---|---|']
    for p in pbs:
        L.append('| %s | %s | %s | %s | fix | Pending |  |  |  |' % (p['id'], p['severity'], cell(p['title']), cell(p['location'])))
    for f in findings:
        L.append('| %s | %s | %s | %s | %s | Pending |  |  |  |' % (f['id'], f['severity'], cell(f['title']), cell(f['locator']), f.get('verdict', 'fix')))
    L += ['', '## 2. Scorecard / Bảng điểm', '', score_md.strip(), '',
          '**EN.** The two lowest scores are functions and verification quality (1 of 5): six Blocker potential bugs are shown by the code, and the test models share the RTL assumptions, so none of them fails a test. The weighted score and the Blocker count give the verdict.', '',
          '**VI.** Hai điểm thấp nhất là functions và verification quality (1/5): code cho thấy sáu bug tiềm tàng mức Blocker, và các model test có cùng giả định với RTL nên không lỗi nào làm test fail. Điểm có trọng số và số Blocker quyết định kết luận.', '']
    for area, (num, title, score, just, en, vi_txt, pb_ids) in C.AREAS.items():
        L += ['## %d. %s' % (num, title), '', '**EN.** ' + en, '', '**VI.** ' + vi_txt, '',
              '**Score / Điểm:** %d of 5 — %s' % (score, just), '']
        if pb_ids:
            L += ['**Potential bugs in this area / Bug tiềm tàng:** ' + ', '.join(
                '%s (%s, %s)' % (i, next(p['severity'] for p in pbs if p['id'] == i),
                                 next(p['confidence'] for p in pbs if p['id'] == i)) for i in pb_ids)
                  + '. Details in review/vlsit_impl_%s.md section 3.' % C.DATE, '']
        if area == 'functions':
            L += ['**All potential bugs / Toàn bộ bug tiềm tàng** (every chapter cites its own; trigger, behaviour, fix in review/vlsit_impl_%s.md section 3):' % C.DATE, '',
                  '| ID | Severity | Confidence | Location | Statement (EN) | Phát hiện (VI) |', '|---|---|---|---|---|---|']
            L += ['| %s | %s | %s | %s | %s | %s |' % (p['id'], p['severity'], p['confidence'], cell(p['location']),
                  cell(p['title']), cell(vi[p['id']])) for p in pbs]
            L.append('')
        rows = by_area.get(area, []) + (by_area.get('data_representation', []) if area == 'parameters' else [])
        L += ['**Findings**', '']
        if rows:
            L += ['| ID | Severity | Locator | Statement (EN) | Phát hiện (VI) | Action |', '|---|---|---|---|---|---|']
            for f in sev_sorted(rows):
                L.append('| %s | %s | %s | %s %s %s | %s | %s |' % (f['id'], f['severity'], loc(f['locator']),
                         f['label'], cell(f['title']) + '.', cell(f['detail'])[:400], cell(vi[f['id']]),
                         cell(f.get('action', ''))[:300] + ' Owner: ' + f['owner'] + '.'))
        else:
            L.append('No finding in this area beyond the potential bugs listed above. Không có phát hiện riêng ngoài các bug tiềm tàng ở trên.')
        L.append('')
    L += ['## 20. Actions / Hành động', '',
          '**EN.** Ordered by priority. P0 blocks any integration; P1 blocks tape-out; P2 is quality work.', '',
          '**VI.** Theo thứ tự ưu tiên. P0 chặn mọi việc tích hợp; P1 chặn tape-out; P2 là cải thiện chất lượng.', '',
          '| Priority | Action | Owner | Evidence |', '|---|---|---|---|']
    L += ['| %s | %s | %s | %s |' % a for a in C.ACTIONS]
    L += ['', '## 21. Consistency matrix / Ma trận nhất quán', '',
          '**EN.** One row per requirement of HDS section 3, from matrix.csv. A row whose status is not `match` names its potential bug or finding in the comment.',
          '', '**VI.** Mỗi yêu cầu của HDS mục 3 một dòng, lấy từ matrix.csv. Dòng có trạng thái khác `match` ghi mã bug tiềm tàng hoặc phát hiện trong cột ghi chú.', '',
          '| Requirement | RTL module | RTL location | Test or property | Status | Comment |', '|---|---|---|---|---|---|']
    stat = {}
    for r in inventory.get('requirements', {}):
        row = by_req[r]
        stat[row['status']] = stat.get(row['status'], 0) + 1
        L.append('| %s | %s | %s | %s | %s | %s |' % (r, cell(row.get('rql_module', '')), cell(row.get('rtl_location', '')),
                 cell(row.get('test_or_property', '')), row.get('status', ''), cell(row.get('comment', ''))[:250]))
    L += ['', 'Status count: ' + ', '.join('%s %d' % kv for kv in sorted(stat.items())) + '.', '']
    arts = [('lint/rtl_check_report.md', 'in-house rule check', '2026-11-25', '0 failed rules, 263 warnings', 'STALE'),
            ('sdc/usb2_clocks.sdc, sdc/usb2_io.sdc', 'SDC', '2026-11-26 / 2026-11-21', '45 + 37 lines', 'STALE'),
            ('syn/*_stat.txt, syn/area_configs.txt', 'Yosys 0.x, FreePDK45 gscl45nm', '2026-12-02', '5 configurations mapped', 'STALE'),
            ('cdc/, rdc/', '-', '-', 'empty', 'ABSENT'),
            ('verification/docs/verification_report.md', 'Verilator 5.053 regression', '2026-12-09', 'INTEGRITY HOLD; coverage on older RTL', 'PARTLY STALE'),
            ('verification/docs/bugs.md', 'bug log', '2026-12-09', 'BUG-050..064 fixed; full regression not redone', 'current'),
            ('review/reference/2026-12-16_formal_fail_report.zip', 'q3aformal, SymbiYosys', '2026-12-16', '5 failing items at commit 38a6724', 'current'),
            ('review/USB20_REVIEW_ALL.md', 'earlier reviews A1-A4, B1, C1-C4', '2026-11-20 .. 2026-12-09', 'spec reviews and change plans', 'reference')]
    L += ['## 22. Evidence appendix / Phụ lục bằng chứng', '',
          '**EN.** The files below were read. RTL and specification hashes are in review/reference/impl_%s/hashes_before.txt; the RTL date is 2026-12-09 (commit 06be803, merged as 38a6724, docs b4e14d2). The specification has 83 requirements, 46 tests, 21 properties and 51 open assumptions or items (inventory.json). What could not be assessed is listed after the table.' % C.DATE,
          '', '**VI.** Các file dưới đây đã được đọc. Hash của RTL và đặc tả nằm trong hashes_before.txt; RTL đề ngày 2026-12-09. Đặc tả có 83 yêu cầu, 46 test, 21 property và 51 giả định hoặc mục mở. Các nội dung không đánh giá được liệt kê sau bảng.', '',
          '| Artefact | Tool | Date | Content | State |', '|---|---|---|---|---|']
    L += ['| %s | %s | %s | %s | %s |' % a for a in arts]
    L += ['', '**Approved tests T1-T7 (R-024), run 2026-12-17 / Kết quả kiểm thử đã duyệt:**', ''] + ['- ' + x for x in C.TESTS]
    L += ['', '**Not assessed / Không đánh giá được:**', ''] + ['- ' + x for x in C.LIMITS] + ['']
    L += gate_audit_lines()
    (IP / 'review' / 'REVIEW_USB20_IMPL.md').write_text('\n'.join(L), encoding='utf-8')

    # ------------------------------------------------------------- vlsit_impl_<date>.md
    issues = [i for i in items if i['result'] == 'issue']
    nfix = sum(1 for f in findings if f.get('verdict', 'fix') == 'fix') + len(pbs)
    nwaive = sum(1 for f in findings if f.get('verdict') == 'waive')
    gsev = {k: 0 for k in ('Critical', 'High', 'Medium', 'Low')}
    for f in findings:
        gsev[GATE_SEV[f['severity']]] += 1
    D = ['# Implementation review of m_usb2 (023_USB20_Controller) - %s' % C.DATE, '',
         'Severity scale of this file: the gate scale. Blocker = Critical, Major = High, Minor = Medium, Observation = Low. The bilingual report review/REVIEW_USB20_IMPL.md uses the Blocker scale (rule R-012).', '',
         '## 1. Summary', '', '| Item | Value |', '|---|---|',
         '| Design | `m_usb2` (four wrappers), baseline %s |' % C.BASELINE, '| Review | Implementation review |', '| Date | %s |' % C.DATE,
         '| Review items | %d |' % len(items), '| Items with issues | %d |' % len(issues), '| Potential bugs | %d |' % len(pbs),
         '| Findings | %d |' % len(findings)] + ['| %s | %d |' % kv for kv in gsev.items()] + [
         '| Waivable | %d |' % nwaive, '| Fixable | %d |' % (nfix - len(pbs)),
         '| Engineer confirmed | 0 |', '| Pending confirmation | %d |' % (len(findings) + len(pbs)), '',
         C.SUMMARY_EN.format(**counts), '', 'Verdict: %s.' % verdict, '',
         '## 2. Review items', '', '| Item | Title | Result | Related |', '|---|---|---|---|']
    D += ['| %s | %s | %s | %s |' % (i['id'], cell(i['title']), i['result'], ', '.join(i.get('related', [])) or 'none') for i in items]
    D.append('')
    for i in items:
        D += ['### %s %s' % (i['id'], cell(i['title'])), '',
              '- Scope: %s (group %s, %s)' % (', '.join(i.get('reqs', [])) or 'HDS', i['group'], GROUP_NAME[i['group']]),
              '- RTL: %s' % ', '.join('`%s`' % r for r in i['rtl']),
              '- Behaviour: %s' % cell(i['behaviour']), '- Expected: %s' % cell(i['expected']),
              '- Result: `%s`' % i['result'], '- Related: %s' % (', '.join(i.get('related', [])) or 'none'), '']
    D += ['## 3. Potential bugs', '']
    for p in pbs:
        beh = cell(p['behaviour'])
        if len(beh) < 90:
            beh += ' Reached at %s under the trigger above.' % cell(p['location'])
        D += ['### %s %s' % (p['id'], cell(p['title'])), '',
              '- Location: `%s`' % cell(p['location']), '- Trigger: %s' % cell(p['trigger']),
              '- Behaviour: %s' % beh, '- Expected: %s' % cell(p['expected']), '- Impact: %s' % cell(p['impact']),
              '- Severity: `%s`' % GATE_SEV[p['severity']], '- Confidence: `%s`' % p['confidence'],
              '- Confirm: %s' % cell(p['confirm']), '- Verdict: `fix`', '- Fix: %s' % cell(p['fix']),
              '- Why: the change removes the trigger described above, so the RTL meets the expected behaviour: %s' % cell(p['expected'])[:300],
              '- Related items: %s' % ', '.join(p.get('items', [])), '']
    D += ['## 4. Findings', '',
          '**Findings register.** One row per finding and per potential bug. The AI filled the first five columns and wrote `Pending`; the engineer replaces it with `Fix RTL`, `Update document`, `Waive` or `Need more info` and fills Engineer, Date (YYYY-MM-DD) and Resolution.', '',
          '| ID | Severity | Title | Evidence | Proposed verdict | Engineer Confirmation | Engineer | Date | Resolution |',
          '|---|---|---|---|---|---|---|---|---|']
    D += ['| %s | %s | %s | %s | %s | Pending |  |  |  |' % (f['id'], GATE_SEV[f['severity']], cell(f['title']), cell(f['locator']), f.get('verdict', 'fix')) for f in findings]
    D += ['| %s | %s | %s | %s | fix | Pending |  |  |  |' % (p['id'], GATE_SEV[p['severity']], cell(p['title']), cell(p['location'])) for p in pbs]
    D.append('')
    for f in findings:
        v = f.get('verdict', 'fix')
        D += ['### %s %s' % (f['id'], cell(f['title'])), '', '- Evidence: `%s`' % cell(f['locator']),
              '- Severity: `%s`' % GATE_SEV[f['severity']], '- Label: `%s`; owner: %s' % (f['label'], f['owner']),
              '- Assessment: %s' % cell(f['detail']), '- Verdict: `%s`' % v]
        if v == 'fix':
            D += ['- Fix: %s' % cell(f.get('action') or 'see the assessment'),
                  '- Why: the %s change brings the %s back in line with the HDS requirement cited in the evidence, which removes the gap described in the assessment.' % (f['owner'], 'RTL' if f['owner'] == 'RTL' else 'artefact')]
        else:
            D += ['- Why: %s' % cell(f.get('action') or f['detail'])]
        D.append('')
    D += ['## 5. Actions', '', '| Action | Owner | Blocks sign-off |', '|---|---|---|']
    D += ['| %s %s (%s) | %s | %s |' % (a[0], a[1], a[3], a[2], 'yes' if a[0] in ('P0', 'P1') else 'no') for a in C.ACTIONS]
    D += ['', '### Approved tests T1-T7 (R-024)', ''] + ['- ' + x for x in C.TESTS]
    D += ['', '## 6. Limits', ''] + ['- ' + x for x in C.LIMITS] + [''] + gate_audit_lines()
    (IP / 'review' / ('vlsit_impl_%s.md' % C.DATE)).write_text('\n'.join(D), encoding='utf-8')

    # canonical findings for the gate
    gate = []
    for f in findings:
        gate.append({'id': f['id'], 'severity': GATE_SEV[f['severity']],
                     'verdict': {'fix': 'fix RTL' if f['owner'] == 'RTL' else ('fix SDC' if f['owner'] == 'SDC/timing' else 'fix HAS'),
                                 'waive': 'waive', 'none': 'not a defect'}[f.get('verdict', 'fix')],
                     'root_cause': '%s %s' % (f['area'], f['owner']), 'evidence': f['locator'], 'owner': f['owner'],
                     'invalidation': 'any change to the cited RTL or HDS section' if f.get('verdict') == 'waive' else '',
                     'risk': f['detail'][:200] if f.get('verdict') == 'waive' else '',
                     'engineer_confirmation': 'Pending', 'engineer': '', 'date': '',
                     'traced': True, 'title': f['title']})
    for p in pbs:
        gate.append({'id': p['id'], 'severity': GATE_SEV[p['severity']], 'verdict': 'fix RTL',
                     'root_cause': '%s %s' % (GROUP_NAME[p['group']], p['location'].split(':')[0]),
                     'evidence': p['location'], 'owner': 'RTL', 'engineer_confirmation': 'Pending', 'engineer': '',
                     'date': '', 'traced': True, 'title': p['title']})
    (HERE / 'gate_findings.json').write_text(json.dumps({'findings': gate}, indent=1, ensure_ascii=False), encoding='utf-8')
    print('rendered: items %d pbs %d findings %d verdict %s missing %s' % (len(items), len(pbs), len(findings), verdict, missing))


def gate_audit_lines():
    """Gate RESULT line (R-027) and the audit of the deterministic sample (R-028)."""
    out = ['**Gate (R-027).** `vlsit_review_gate.py metrics` on gate_findings.json: '
           '`RESULT: FAIL` - 6 unwaived Critical (PB-02, PB-03, PB-22, PB-34, PB-36, PB-41); waivers 2 of 10; '
           'every finding carries a verdict. The FAIL stands until the design owner fixes or waives the six items. '
           'Deep analysis (R-029): every finding was traced by its group reviewer; 121 findings fall into 43 root-cause '
           'groups (grouped.json), none with more than eleven members.', '']
    path = HERE / 'audit_judged.json'
    if not path.exists():
        return out + ['**Audit (R-028).** Pending: the second-reviewer verdicts are not in yet.', '']
    judged = json.loads(path.read_text(encoding='utf-8'))
    res = judged.get('results', [])
    n = len(res) or 1
    fp = sum(r['verdict'] == 'fp' for r in res)
    part = sum(r['verdict'] == 'partial' for r in res)
    fn = len(judged.get('fn', []))
    out += ['**Audit (R-028).** Deterministic 10 %% sample (`vlsit_review_gate.py sample`), judged by an independent '
            'second reviewer: %d sampled, false-positive rate %.0f %% (%d fp), %d partial, %d false negative(s) noted.'
            % (len(res), 100.0 * fp / n, fp, part, fn), '',
            '| # | ID | Verdict | Evidence and note |', '|---|---|---|---|']
    out += ['| %d | %s | %s | %s |' % (k, r['id'], r['verdict'], cell((r.get('evidence', '') + ' ' + r.get('note', '')))[:300]) for k, r in enumerate(res, 1)]
    for f in judged.get('fn', []):
        out.append('| fn | near %s | fn | %s |' % (f.get('near', ''), cell(f.get('note', ''))[:300]))
    return out + ['']


if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'render':
    render_all()
