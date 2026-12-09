"""Toggle points of the RTL that cannot toggle because the bit is a constant (2026-12-08).

For every build of env/builds.json that contributed coverage, the DUT is elaborated with yosys (yosys-slang front end, synthesis
branch, flatten, opt -keepdc, so no don't-care is turned into a value). A bit of a net is CONSTANT in a build when every instance of
the module has that bit tied to 0, 1 or left undriven. A toggle point is listed as structurally constant only when it is constant in
EVERY build whose coverage database contains it; a point of a build or a net that the analysis does not know is never listed.

Cross-check: a bit listed as constant must not have toggled in simulation. A constant-1 bit may show one 0->1 at time zero (two-state
initial value); any other hit on a listed bit is a CONTRADICTION, is reported, and the bit is removed from the list.

This is a proposal for a coverage exclusion. It is not applied to the raw figures of merge_coverage.py and it needs the approval of a
person before it may be used for closure.

    python env/scripts/const_bits.py --since r0123          (from the verification folder, after merge_coverage.py)
Output: sim/coverage/const_bits.md, const_bits.csv (every listed point) and const_bits.json (totals)."""
import collections
import csv
import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import merge_coverage as M  # noqa: E402
import vpaths as P  # noqa: E402

YOSYS_ROOT = 'C:/Tools/oss-cad-suite'
TB_DEFAULT = dict(ROLE=0, NUM_EP=4, NUM_HC=4, UTMI_W=8, AXI_DATA_W=32, FIFO_DEPTH=1024, SG_EN=0, LPM_EN=0, SPLIT_EN=0, TSCALE=256,
                  PIPE=0, NUM_DMA_CH=4)
TOPS = {'tb_usb2_utmi_axim': 'm_usb2_top_utmi_axim', 'tb_usb2_axis': 'm_usb2_top_utmi_axis',
        'tb_usb2_ulpi_axim': 'm_usb2_top_ulpi_axim', 'tb_usb2_ulpi_axis': 'm_usb2_top_ulpi_axis'}
INDEXED = re.compile(r'^(.*?)((?:\[\d+\])*)$')


def parameters(b):
    """DUT parameters of a build: the testbench defaults, overridden by the -G options, mapped as the testbench instance maps them."""
    v = dict(TB_DEFAULT)
    for p in b['parameters']:
        if p.startswith('-G'):
            k, val = p[2:].split('=')
            v[k] = int(val)
    names = ['ROLE', 'NUM_EP', 'NUM_HC', 'AXI_DATA_W', 'FIFO_DEPTH', 'SG_EN', 'LPM_EN', 'SPLIT_EN', 'TSCALE']
    if '_utmi_' in TOPS[b['top']]:
        names.append('UTMI_W')
    out = {'PARA_USB2_' + n: v[n] for n in names}
    for n in ('PIPE_PHY_IN', 'PIPE_RX', 'PIPE_CRC', 'PIPE_XREG', 'PIPE_MODE', 'RAM_1P'):
        out['PARA_USB2_' + n] = v['PIPE']
    if TOPS[b['top']].endswith('axis'):
        out['PARA_USB2_PIPE_AXS'] = v['PIPE']
        out['PARA_USB2_NUM_DMA_CH'] = v['NUM_DMA_CH']
    return out


def elaborate(b, work):
    """{(module, local net name): (lsb offset, width, constant bits)} over all instances; constant bits maps offset -> '0', '1' or 'x'."""
    top = TOPS[b['top']]
    rtl = os.path.join(P.IP, 'rtl')
    files = [ln.strip() for ln in open(os.path.join(rtl, 'filelist.f')) if ln.strip() and not ln.startswith('#')]
    out = os.path.join(work, b['name'] + '.json').replace('\\', '/')
    script = os.path.join(work, b['name'] + '.ys')
    g = ' '.join('-G %s=%s' % kv for kv in sorted(parameters(b).items()))
    open(script, 'w').write('plugin -i slang\nread_slang --keep-hierarchy -D VLSIT_SYNTHESIS -D SYNTHESIS --top %s %s %s\n'
                            'hierarchy -top %s\nproc\nflatten\nopt -keepdc\nwrite_json %s\n' % (top, g, ' '.join(files), top, out))
    env = dict(os.environ, PATH=os.pathsep.join([YOSYS_ROOT + '/bin', YOSYS_ROOT + '/lib', os.environ['PATH']]))
    r = subprocess.run([YOSYS_ROOT + '/bin/yosys.exe', '-q', '-s', script], cwd=rtl, capture_output=True, text=True, env=env)
    if r.returncode != 0:
        raise SystemExit('yosys failed for %s:\n%s' % (b['name'], (r.stdout + r.stderr)[-3000:]))
    mod = list(json.load(open(out))['modules'].values())[0]
    os.remove(out)
    scopes = {n: c['attributes']['module'].split('$')[0] for n, c in mod['cells'].items()
              if c['type'] == '$scopeinfo' and c.get('parameters', {}).get('TYPE') == 'module'}
    nets = {}
    for name, e in mod['netnames'].items():
        parts = name.split('.')
        module, local = top, name
        for i in range(len(parts) - 1, 0, -1):
            pre = '.'.join(parts[:i])
            if pre in scopes:
                module, local = scopes[pre], '.'.join(parts[i:])
                break
        lsb, width = e.get('offset', 0), len(e['bits'])
        const = {i: x for i, x in enumerate(e['bits']) if isinstance(x, str)}
        if e.get('upto'):
            const = {}
        key = (module, local)
        if key in nets:
            l0, w0, c0 = nets[key]
            const = {i: x for i, x in c0.items() if const.get(i) == x} if (l0, w0) == (lsb, width) else {}
        nets[key] = (lsb, width, const)
    return nets


def constant_points(keys, nets):
    """The toggle points of one build that are constant in it: {point key: '0' | '1' | 'x'}."""
    dims = collections.defaultdict(list)                  # (module, local) -> highest index per position
    parsed = []
    for key in keys:
        obj, direction = key[4].rsplit(':', 1)
        m = INDEXED.match(obj)
        local, idx = m.group(1), [int(x) for x in re.findall(r'\d+', m.group(2))]
        net = (key[0].rsplit('.', 1)[0], local)
        d = dims[net]
        d.extend([0] * (len(idx) - len(d)))
        for i, x in enumerate(idx):
            d[i] = max(d[i], x)
        parsed.append((key, net, idx))
    out = {}
    for key, net, idx in parsed:
        if net not in nets:
            continue
        lsb, width, const = nets[net]
        if not idx:
            off = 0 if width == 1 else None
        elif len(idx) == 1:
            off = idx[0] - lsb
        elif len(idx) == 2:
            elem = dims[net][1] + 1
            off = idx[0] * elem + idx[1] if lsb == 0 and width == (dims[net][0] + 1) * elem else None
        else:
            off = None
        if off is not None and off in const:
            out[key] = const[off]
    return out


def main():
    a = sys.argv[1:]
    since = int(a[a.index('--since') + 1].lstrip('r')) if '--since' in a else 0
    defs = {b['name']: b for b in json.load(open(P.BUILDS_JSON))}
    rtl_names = set()
    for root, _, fs in os.walk(P.RTL):
        rtl_names.update(f for f in fs if f.endswith(('.sv', '.v')))
    hits, per_build, hit_in = {}, collections.defaultdict(set), collections.defaultdict(set)
    for rid in M.campaign_runs(since):
        dat = os.path.join(P.run_dir(rid), 'coverage.dat')
        if not os.path.exists(dat):
            dat += '.gz'
        if not os.path.exists(dat):
            continue
        build = json.load(open(os.path.join(P.run_dir(rid), 'run_record.json'))).get('build', '?')
        points = {}
        M.parse(dat, points, rtl_names)
        for key, c in points.items():
            if key[3] != 'toggle':
                continue
            hits[key] = hits.get(key, 0) + c
            per_build[build].add(key)
            if c > 0:
                hit_in[build].add(key)
    verdict = {}                                          # point -> {build: constant value}
    unknown = set()
    with tempfile.TemporaryDirectory() as work:
        for build in sorted(per_build):
            if build not in defs or defs[build]['top'] not in TOPS:
                unknown.update(per_build[build])
                print('%-28s not analysed (unit testbench): its %d points are never excluded' % (build, len(per_build[build])), flush=True)
                continue
            found = constant_points(per_build[build], elaborate(defs[build], work))
            for key in per_build[build]:
                if key in found:
                    verdict.setdefault(key, {})[build] = found[key]
                else:
                    unknown.add(key)
            print('%-28s %7d toggle points, %7d constant' % (build, len(per_build[build]), len(found)), flush=True)
    listed = {k: v for k, v in verdict.items() if k not in unknown}
    contradictions = [k for k, v in listed.items()
                      if any(k in hit_in[b] and not (x == '1' and k[4].endswith(':0->1')) for b, x in v.items())]
    bad_bits = {(k[0], k[1], k[2], k[4].rsplit(':', 1)[0]) for k in contradictions}
    listed = {k: v for k, v in listed.items() if (k[0], k[1], k[2], k[4].rsplit(':', 1)[0]) not in bad_bits}
    total, hit = len(hits), sum(1 for c in hits.values() if c > 0)
    c_total, c_hit = len(listed), sum(1 for k in listed if hits[k] > 0)
    res = {'since': since, 'toggle_total': total, 'toggle_hit': hit, 'constant': c_total, 'constant_hit_at_time_zero': c_hit,
           'adjusted_total': total - c_total, 'adjusted_hit': hit - c_hit, 'contradictions': len(contradictions)}
    os.makedirs(P.COV, exist_ok=True)
    json.dump(res, open(os.path.join(P.COV, 'const_bits.json'), 'w'), indent=1)
    with open(os.path.join(P.COV, 'const_bits.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['file', 'line', 'column', 'object', 'constant_value'])
        w.writerows((k[0], k[1], k[2], k[4], '/'.join(sorted(set(v.values())))) for k, v in sorted(listed.items()))
    byfile = collections.Counter(k[0] for k in listed)
    md = ['# Structurally constant toggle points (proposed exclusion, NOT approved)', '',
          'Generated by `env/scripts/const_bits.py --since r%04d` (method in its docstring).' % since, '',
          '| Figure | Toggle coverage |', '|---|---|',
          '| Raw, nothing excluded | %.1f %% (%d/%d) |' % (100.0 * hit / total, hit, total),
          '| Without the %d constant points (proposal) | %.1f %% (%d/%d) |' % (c_total, 100.0 * res['adjusted_hit'] / res['adjusted_total'],
                                                                        res['adjusted_hit'], res['adjusted_total']),
          '', 'Cross-check: %d listed points toggled in simulation in a way a constant cannot (their bits were removed from the list).' % len(contradictions),
          '', '| File | Constant points |', '|---|---|'] + ['| %s | %d |' % x for x in byfile.most_common()]
    open(os.path.join(P.COV, 'const_bits.md'), 'w').write('\n'.join(md) + '\n')
    for k in contradictions[:10]:
        print('contradiction', k, hits[k])
    print('raw %.1f %% (%d/%d); constant %d; without them %.1f %% (%d/%d); contradictions %d' % (
        100.0 * hit / total, hit, total, c_total, 100.0 * res['adjusted_hit'] / res['adjusted_total'], res['adjusted_hit'],
        res['adjusted_total'], len(contradictions)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
