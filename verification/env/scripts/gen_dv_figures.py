"""Figures of docs/dv_spec.md (R-296): writes the editable draw.io source and the SVG of each figure from one description, so the two
cannot differ. Run from the verification folder:  python env/scripts/gen_dv_figures.py
Block names are the module, task or file names of the code. Styles: active (drives the DUT), passive (observes), DUT, data file,
whitebox (a checker that reads a signal inside the DUT)."""
import os
import sys
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vpaths as P  # noqa: E402

STYLE = {  # name: (fill, stroke, stroke width, dash)
    'active': ('#dae8fc', '#1f4e99', 1.5, ''),
    'passive': ('#d5e8d4', '#2f6b2f', 1.5, '6 3'),
    'white': ('#f8cecc', '#a31f1f', 1.5, '6 3'),
    'dut': ('#fff2cc', '#b8860b', 3, ''),
    'data': ('#f5f5f5', '#555555', 1, ''),
    'group': ('none', '#888888', 1, '3 3'),
}
LEGEND = [('active', 'active: drives the DUT or the run'), ('passive', 'passive: observes and checks'),
          ('white', 'checker that reads a signal inside the DUT'), ('dut', 'DUT boundary'), ('data', 'file')]

# figure: (width, height, nodes {id: (x, y, w, h, style, [lines])}, edges [(from, to, label)])
FIG1 = (1180, 760, {
    'gen': (20, 20, 250, 74, 'active', ['tests/usb20/gen_*.py', 'usb2lib.py, hostlib.py, devlib.py', '(scenario and expected values)']),
    'json': (20, 130, 250, 46, 'data', ['spec/csr/regs_usb2.json']),
    'ops': (340, 28, 220, 56, 'data', ['tests/ops/<name>_s<seed>.ops', '(one operation per line)']),
    'itp': (630, 20, 300, 74, 'active', ['operation interpreter + chk()', 'env/tb/tb_usb2_utmi_axim.sv', '(scoreboard of the run)']),
    'run': (980, 28, 180, 56, 'passive', ['env/scripts/run.py', '(verdict from sim.log)']),
    'apb': (40, 240, 220, 56, 'active', ['apb_bfm: apb_xfer()', 'a_apb']),
    'phy': (40, 340, 220, 70, 'active', ['usb_phy_bfm: phy_send()', 'line state, SOF keep-alive,', 'PHY clock stop model']),
    'ulpi': (40, 450, 220, 56, 'active', ['ulpi_phy_bfm.sv (ULPI builds)', 'a_ulpi_bus']),
    'mem': (40, 550, 220, 70, 'active', ['axi_mem_model (AXI4 subordinate)', 'errors, back-pressure', 'a_axim, a_axim_win']),
    'dut': (470, 240, 260, 380, 'dut', ['DUT', 'm_usb2_top_utmi_axim', '(or _ulpi_axim, _utmi_axis,', '_ulpi_axis)']),
    'mon': (900, 240, 240, 62, 'passive', ['mon_usb: DUT transmit packets', 'SOF checks, a_utmi_tx']),
    'pins': (900, 330, 240, 70, 'passive', ['pin checkers', 'a_utmi_w16, a_utmi_mode,', 'a_phy_row']),
    'white': (900, 430, 240, 62, 'white', ['a_irq_level (u_irq)', 'a_susp_handoff (u_utmilp)']),
    'bins': (630, 680, 300, 56, 'data', ['bins.txt (markers), coverage.dat,', 'sim.log, run_record.json']),
    'cov': (980, 680, 180, 56, 'passive', ['merge_coverage.py', '(RTL code coverage)']),
}, [
    ('json', 'gen', 'register map'), ('gen', 'ops', 'writes'), ('ops', 'itp', '+ops='), ('itp', 'run', 'RESULT'),
    ('itp', 'apb', 'R W P', [(700, 150), (300, 150), (300, 268)]), ('itp', 'phy', 'TK DT HS PIN', [(700, 150), (315, 150), (315, 365)]), ('itp', 'mem', 'MW MC AXE BP', [(700, 150), (330, 150), (330, 565)]),
    ('apb', 'dut', 'APB4', [(440, 285)]), ('phy', 'dut', 'UTMI+ rx, linestate', [(440, 390)]), ('ulpi', 'dut', 'ULPI', [(440, 478)]), ('mem', 'dut', 'AXI4', [(440, 600)]),
    ('dut', 'mon', 'UTMI+ transmit'), ('dut', 'pins', 'mode pins'), ('dut', 'white', 'internal signals'),
    ('mon', 'itp', 'packet queue (XH XD XT)', [(1020, 150), (860, 150)]), ('dut', 'bins', 'coverage'), ('bins', 'cov', 'coverage.dat'),
])

FIG2 = (1100, 720, {
    'top': (20, 20, 1060, 560, 'group', ['module tb_usb2_utmi_axim (top module of the build)']),
    'clk': (50, 80, 250, 70, 'active', ['clk_phy (16.667 ns, 33.333 ns', 'for 16-bit), clk_bus (10 ns),', 'rst_n; ops PCLK, CLK, RST']),
    'plus': (50, 180, 250, 62, 'data', ['plusargs: +ops +out +seed', '+vcd, nc_*, stop1']),
    'itp': (50, 280, 250, 62, 'active', ['operation interpreter', 'chk(), cp_close(), finish_run()']),
    'bfm': (50, 390, 250, 80, 'active', ['apb_xfer, phy_send,', 'axi_mem_model,', 'ulpi_phy_bfm (ULPI builds)']),
    'dut': (420, 150, 270, 300, 'dut', ['dut: m_usb2_top_*', 'parameters from builds.json', '(ROLE, NUM_EP, NUM_HC, UTMI_W,', 'SG_EN, LPM_EN, TSCALE, PIPE)']),
    'core': (450, 300, 210, 110, 'group', ['u_core: u_regs/u_irq,', 'gen_utmi.u_utmilp or', 'gen_ulpi.u_phyif']),
    'mon': (800, 110, 250, 62, 'passive', ['mon_usb: queues q_pkt']),
    'chk': (800, 220, 250, 110, 'passive', ['port assertions: a_apb,', 'a_axim, a_axim_win, a_utmi_tx,', 'a_utmi_w16, a_utmi_mode,', 'a_phy_row']),
    'white': (800, 380, 250, 62, 'white', ['a_irq_level, a_susp_handoff']),
    'wd': (420, 490, 270, 56, 'passive', ['watchdog (op WD)']),
    'test': (50, 620, 520, 70, 'active', ['test layer: one generator per test (tests/usb20/gen_*.py),', 'registered in testlist.csv; selects a build and writes the .ops file']),
    'units': (420, 20, 270, 56, 'active', ['separate tops: tb_xreg, tb_cfgchk,', 'env/formal/fml_*.sby']),
    'sram': (700, 620, 350, 70, 'data', ['models/reference_models/sram_fault.sv', '(replaces the RAM cell in the fault build)']),
}, [
    ('clk', 'dut', 'clocks, resets'), ('plus', 'itp', 'options'), ('itp', 'bfm', 'task calls'), ('bfm', 'dut', 'APB4, UTMI+/ULPI, AXI4'),
    ('dut', 'mon', 'transmit stream'), ('dut', 'chk', 'port signals'), ('core', 'white', 'internal signals'), ('wd', 'itp', 'time limit'),
    ('units', 'dut', 'same RTL files'),
    ('test', 'itp', '+ops file', [(30, 620), (30, 311), (50, 311)]), ('sram', 'dut', 'RAM model'),
])


def anchor(a, b):
    """Points on the borders of the two rectangles along the line of their centres."""
    def clip(r, tx, ty):
        cx, cy = r[0] + r[2] / 2.0, r[1] + r[3] / 2.0
        dx, dy = tx - cx, ty - cy
        if dx == 0 and dy == 0:
            return cx, cy
        s = min((r[2] / 2.0) / abs(dx) if dx else 1e9, (r[3] / 2.0) / abs(dy) if dy else 1e9)
        return cx + dx * s, cy + dy * s
    return (clip(a, b[0] + b[2] / 2.0, b[1] + b[3] / 2.0), clip(b, a[0] + a[2] / 2.0, a[1] + a[3] / 2.0))


def svg(fig, title):
    w, h, nodes, edges = fig
    total = h + 70
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" font-family="Arial" font-size="13">' % (w, total, w, total),
           '<title>%s</title>' % escape(title), '<rect width="100%" height="100%" fill="white"/>']
    labels = []
    for x, y, nw, nh, st, lines in nodes.values():
        f, s, sw, d = STYLE[st]
        out.append('<rect x="%d" y="%d" width="%d" height="%d" rx="4" fill="%s" stroke="%s" stroke-width="%s"%s/>' % (x, y, nw, nh, f, s, sw, ' stroke-dasharray="%s"' % d if d else ''))
        top = y + 18 if st in ('dut', 'group') else y + nh / 2.0 - (len(lines) - 1) * 8 + 4
        for i, t in enumerate(lines):
            out.append('<text x="%.0f" y="%.0f" text-anchor="middle">%s</text>' % (x + nw / 2.0, top + 16 * i, escape(t)))
    for e in edges:
        a, b, label = e[:3]
        via = e[3] if len(e) > 3 else []
        ra, rb = nodes[a], nodes[b]
        first = (via[0][0], via[0][1], 0, 0) if via else rb
        last = (via[-1][0], via[-1][1], 0, 0) if via else ra
        pts = [anchor(ra, first)[0]] + list(via) + [anchor(last, rb)[1]]
        out.append('<polyline points="%s" fill="none" stroke="#333" stroke-width="1.2"/>' % ' '.join('%.0f,%.0f' % p for p in pts))
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        n = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5 or 1.0
        ux, uy = (x2 - x1) / n, (y2 - y1) / n
        out.append('<polygon points="%.0f,%.0f %.0f,%.0f %.0f,%.0f" fill="#333"/>' % (x2, y2, x2 - 10 * ux - 4 * uy, y2 - 10 * uy + 4 * ux, x2 - 10 * ux + 4 * uy, y2 - 10 * uy - 4 * ux))
        segs = list(zip(pts[:-1], pts[1:]))
        (p, q) = max(segs, key=lambda s: (s[1][0] - s[0][0]) ** 2 + (s[1][1] - s[0][1]) ** 2) if via else segs[0]
        mx, my = (p[0] + q[0]) / 2.0, (p[1] + q[1]) / 2.0
        labels.append((mx, my, label))
    for mx, my, label in labels:
        lw = len(label) * 5.6 + 6
        out.append('<rect x="%.0f" y="%.0f" width="%.0f" height="14" fill="white"/>' % (mx - lw / 2.0, my - 10, lw))
        out.append('<text x="%.0f" y="%.0f" text-anchor="middle" font-size="11" fill="#222">%s</text>' % (mx, my + 1, escape(label)))
    x = 20
    out.append('<text x="20" y="%d" font-weight="bold">Legend (arrow = direction of the connection)</text>' % (h + 20))
    for st, text in LEGEND:
        f, s, sw, d = STYLE[st]
        out.append('<rect x="%d" y="%d" width="26" height="16" fill="%s" stroke="%s" stroke-width="%s"%s/>' % (x, h + 32, f, s, sw, ' stroke-dasharray="%s"' % d if d else ''))
        out.append('<text x="%d" y="%d" font-size="11">%s</text>' % (x + 32, h + 44, escape(text)))
        x += 45 + len(text) * 6
    out.append('</svg>')
    return '\n'.join(out) + '\n'


def drawio(fig, title):
    w, h, nodes, edges = fig
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']

    def style(st):
        f, s, sw, d = STYLE[st]
        return 'rounded=1;whiteSpace=wrap;html=1;fillColor=%s;strokeColor=%s;strokeWidth=%s;%s%s' % (
            f, s, sw, 'dashed=1;' if d else '', 'verticalAlign=top;' if st in ('dut', 'group') else '')

    def vertex(cid, value, st, x, y, nw, nh):
        cells.append('<mxCell id="%s" value="%s" style="%s" vertex="1" parent="1"><mxGeometry x="%d" y="%d" width="%d" height="%d" as="geometry"/></mxCell>'
                     % (cid, escape(value, {'"': '&quot;'}), style(st), x, y, nw, nh))
    for nid, (x, y, nw, nh, st, lines) in nodes.items():
        vertex(nid, '<br>'.join(lines), st, x, y, nw, nh)
    for i, e in enumerate(edges):
        a, b, label = e[:3]
        via = e[3] if len(e) > 3 else []
        geo = '<Array as="points">%s</Array>' % ''.join('<mxPoint x="%d" y="%d"/>' % p for p in via) if via else ''
        cells.append('<mxCell id="e%d" value="%s" style="endArrow=classic;html=1;" edge="1" parent="1" source="%s" target="%s"><mxGeometry relative="1" as="geometry">%s</mxGeometry></mxCell>'
                     % (i, escape(label, {'"': '&quot;'}), a, b, geo))
    x = 20
    for i, (st, text) in enumerate(LEGEND):
        vertex('lg%d' % i, 'Legend: ' + text, st, x, h + 20, 200, 40)
        x += 215
    return '<mxfile><diagram name="%s"><mxGraphModel><root>%s</root></mxGraphModel></diagram></mxfile>\n' % (escape(title), ''.join(cells))


def main():
    for name, fig, title in (('dv_fig_env', FIG1, 'Environment'), ('dv_fig_tb', FIG2, 'Testbench structure')):
        open(os.path.join(P.DOCS, name + '.svg'), 'w', encoding='utf-8').write(svg(fig, title))
        open(os.path.join(P.DOCS, name + '.drawio'), 'w', encoding='utf-8').write(drawio(fig, title))
        print('wrote docs/%s.svg and .drawio' % name)


if __name__ == '__main__':
    main()
