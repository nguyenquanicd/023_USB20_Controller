"""Writes docs/dv_spec.md, the design verification specification, as-built issue (R-248, R-290 to R-296).
Test inventory, results, coverage and audit figures are read from the run records; every `path:line` is searched in the file at
generation time (the script stops when a cited text is gone). Run from the verification folder:
    python env/scripts/gen_dv_spec.py --since r0209"""
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vpaths as P  # noqa: E402
import header_check as H  # noqa: E402
import merge_coverage as M  # noqa: E402

DATE = '2026-12-08'
os.chdir(P.V)


def read(p):
    return open(os.path.join(P.IP, p), encoding='utf-8', errors='replace').read()


def loc(path, text):
    """`path:line` of the first line that contains text (path relative to the IP folder)."""
    for n, ln in enumerate(read(path).split('\n'), 1):
        if text in ln:
            return '`%s:%d`' % (path, n)
    raise SystemExit('gen_dv_spec: %r not found in %s' % (text, path))


def nlines(path):
    return len(read(path).rstrip('\n').split('\n'))


def table(head, rows):
    clean = lambda c: str(c).replace('|', '/').replace('\n', ' ').replace('<', '(').replace('>', ')')
    return ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)] + ['| ' + ' | '.join(clean(c) for c in r) + ' |' for r in rows]


TB = 'verification/env/tb/tb_usb2_utmi_axim.sv'
RUN = 'verification/env/scripts/run.py'
since = int(sys.argv[sys.argv.index('--since') + 1].lstrip('r'))

# ---------------------------------------------------------------- run records
runs = []
for ln in open(P.INDEX):
    p = ln.strip().split(',')
    if len(p) >= 3 and p[0].startswith('r') and int(p[0][1:].split('_')[0]) >= since and not p[1].startswith(('t_flip', 't_mut', 't_cov')):
        rec = json.load(open(os.path.join(P.run_dir(p[0]), 'run_record.json')))
        runs.append((p[0], p[1], p[2], rec))
final = {}
for rid, test, verdict, rec in runs:          # the last run of each test, build and scenario file
    key = (test, rec.get('build', ''), next((k for k in rec.get('input_sha256', {}) if k.endswith('.ops')), ''))
    final[key] = (rid, verdict, rec)
by_test = {}
for (test, _, _), v in final.items():
    by_test.setdefault(test, []).append(v)
testlist = [r for r in csv.DictReader(open(P.TESTLIST)) if r['test'] and not r['test'].startswith('#')]
names = []
for r in testlist:
    if r['test'] not in names:
        names.append(r['test'])
headers = {}
for r in testlist:
    if r['kind'] == 'sim' and r['source'] != '-':
        f, rr = H.parse(H.docstring(os.path.join(P.TESTS, r['source'].split(':')[0])))
        for t in re.findall(r'\bt_[a-z0-9_]+', f.get('Test ID and title', '')):
            headers.setdefault(t, (f, rr))
for t in names:
    tc = os.path.join(P.TESTS, 'tc_%s.txt' % t)
    if os.path.exists(tc):
        headers[t] = H.parse(H.docstring(tc))
waves = {}
if os.path.exists(os.path.join(P.SIMOUT, 'waveform_index.csv')):
    for r in csv.DictReader(open(os.path.join(P.SIMOUT, 'waveform_index.csv'))):
        waves[r.get('test', '')] = r.get('waveform', r.get('path', 'yes'))
cov = json.load(open(os.path.join(P.COV, 'code_coverage.json')))['totals']
flip = list(csv.DictReader(open(os.path.join(P.SIMOUT, 'flip_audit.csv'))))
fl = {k: sum(int(r[k] or 0) for r in flip) for k in ('flipped_checks', 'detected', 'undetected', 'not_run', 'static_flags')}


def pct(k):
    return '%.1f %% (%d of %d points)' % (100.0 * cov[k]['hit'] / cov[k]['total'], cov[k]['hit'], cov[k]['total']) if k in cov else 'not measured'


inv, fails, npass, nfail, nnone = [], [], 0, 0, 0
for t in names:
    f, rr = headers.get(t, ({}, {}))
    rows = [r for r in testlist if r['test'] == t]
    vs = by_test.get(t, [])
    bad = [v for v in vs if v[1] != 'PASS']
    if not vs:
        res = 'not run'
        nnone += 1
    elif bad:
        res = 'fail, %d of %d runs (%s)' % (len(bad), len(vs), bad[0][0])
        nfail += 1
        first = (bad[0][2].get('results', {}).get('failures') or [bad[0][2].get('results', {}).get('summary', '')])[0]
        rid = bad[0][0].split('_')[0]
        known = [ln for ln in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'docs', 'bugs.md'), encoding='utf-8').read().split(chr(10) + '- ')[1:] if ln.startswith('BUG-') and ' (open' in ln[:20] and rid in ln]
        fails.append((t, 'sim/%s/sim.log: %s' % (bad[0][0], str(first)[:120]), 'RTL defect %s, see docs/bugs.md' % known[0].split()[0] if known else 'see sim.log',
                      'open, RTL not changed' if known else 'not triaged'))
    else:
        res = 'pass, %d runs (%s to %s)' % (len(vs), min(v[0] for v in vs).split('_')[0], max(v[0] for v in vs).split('_')[0])
        npass += 1
    builds = sorted({r['target'] for r in rows})
    reqs = ', '.join(sorted(set(re.findall(r'(?:REQ-[A-Z]+-\d+|ERR-\d+|DEC-\d+)', f.get('Requirements and features', '')))))[:90]
    disturb = 'fault injection' if t.startswith('t_fi') else 'random' if 'rand' in t else 'none or protocol errors of the scenario'
    inv.append(('%s (%s)' % (t, ', '.join(builds)[:60]), ', '.join(sorted(rr))[:60] or 'no list', (f.get('Purpose') or f.get('Test ID and title') or rows[0]['kind'])[:140],
                '%d' % len(rr) if rr else 'no list', reqs or 'no row', rows[0]['kind'], disturb, 'yes' if t in waves else 'no', res))

# ---------------------------------------------------------------- document
L = []
A = L.append
A('# USB 2.0 controller - Design Verification Specification')
A('')
L += table(['Item', 'Value'], [
    ('Document', 'verification/docs/dv_spec.md'), ('IP', 'USB 2.0 controller, tops m_usb2_top_{utmi,ulpi}_{axim,axis}, folder 023_USB20_Controller'),
    ('Version', '0.1'), ('Issue', 'as-built (after the coverage regression of %s; no design issue was written before the environment)' % DATE), ('Date', DATE),
    ('Status', 'Draft for engineering review. No part of this document is a sign-off.'), ('Author', 'AI agent (Claude), R-117'),
    ('Companion documents', '../../spec/VLSIT_USB20_CONTROLLER_HDS.md, plan_verification_plan.md, plan_vplan.csv, bugs.md, verification_report.md'),
    ('Diagram source', 'dv_fig_env.drawio, dv_fig_tb.drawio (generated by ../env/scripts/gen_dv_figures.py)')])
A('')
A('**How to read this document.** Every number was read from a file of this repository on %s; file references use `path:line` relative '
  'to the IP folder; run folders are `verification/sim/rNNNN_*`. Where no file shows a fact the text says "unknown", "not measured" or '
  '"not implemented". Sections 2 to 8 describe the method and the environment, 9 to 11 the tests, results and coverage, 12 and 13 the gaps. '
  'It is generated by `verification/env/scripts/gen_dv_spec.py`. No RTL file was changed to write it; two test generators were '
  'strengthened during the same task (section 12.1).' % DATE)
A('')
A('---')
A('')
A('## 1. Introduction')
A('### 1.1 Purpose')
A('Lets a verification engineer who has not seen the code review the environment, write a test, judge what a passing test means and read the results.')
A('### 1.2 Scope')
A('In scope:')
A('')
A('- the RTL of `rtl/filelist.f` with the four wrappers (UTMI+ or ULPI; AXI4 master DMA or AXI4 slave windows);')
A('- the builds of `verification/env/env/builds.json` (device, host, dual role; UTMI+ 8 and 16 bit; ULPI; pipeline options; maximum counts);')
A('- simulation (Verilator), bounded formal (SymbiYosys) and static checks; results of %s.' % DATE)
A('')
A('Out of scope:')
A('')
A('- interoperability with real USB stacks and USB-IF compliance: needs an FPGA prototype and a PHY (section 12.2);')
A('- electrical behaviour, board, PHY: outside the IP;')
A('- gate-level, power-aware and X-propagation simulation, CDC and RDC tool sign-off, DFT: not run (section 12.2).')
A('### 1.3 References')
L += table(['Key', 'Document'], [('HDS', 'spec/VLSIT_USB20_CONTROLLER_HDS.md'), ('PLAN', 'verification/docs/plan_verification_plan.md (G0 approved 2026-11-21)'),
                                 ('USB2', 'USB 2.0 specification'), ('UTMI', 'UTMI 1.05 and UTMI+ 1.0'), ('ULPI', 'ULPI 1.1'), ('AMBA', 'APB4, AXI4')])
A('### 1.4 Abbreviations')
L += table(['Term', 'Meaning'], [('DUT', 'design under test'), ('BFM', 'bus functional model'), ('ops file', 'text file with one harness operation per line'),
                                 ('UTMI+ / ULPI', 'PHY interfaces of USB 2.0'), ('REQ, ERR, DEC, BUG, FND', 'requirement, error case, decision, bug, finding'),
                                 ('CHK', 'functional checkpoint of a scenario'), ('flip audit', 'run in which every expected value is inverted')])
A('')
A('## 2. Verification strategy')
A('### 2.1 Goals')
for i, g in enumerate(['Every packet the DUT sends has the right PID, CRC, payload and response gap, judged by the harness packet monitor.',
                       'Every register behaves as the CSR description says, judged by reads against values computed from spec/csr/regs_usb2.json.',
                       'The bus interfaces APB4, AXI4, UTMI+ and ULPI follow their protocol rules, judged by port assertions of the harness.',
                       'Data moved through DMA or windows is unchanged, judged by memory compares of the harness.',
                       'Error and recovery cases of the specification end in the specified status, judged by register and packet checks.',
                       'RTL code coverage (line, branch, toggle) is above 70 percent in each kind, judged by merged Verilator coverage.'], 1):
    A('%d. %s' % (i, g))
A('### 2.2 Levels')
L += table(['Level', 'Scope', 'Location', 'Simulator or tool', 'Oracle'], [
    ('Formal', 'CRC5/CRC16, FIFO, over-current filter, interrupt and reset logic', 'env/formal', 'SymbiYosys, Yosys, z3 (bounded)', 'assertions of the fml_*.sv harnesses'),
    ('Unit', 'register crossing m_usb2_xreg; configuration check', 'env/tb/tb_xreg.sv, tb_cfgchk.sv', 'Verilator', 'self-checking testbench'),
    ('Block', 'a wrapper with BFMs', 'env/tb/tb_usb2_*.sv, tests/usb20', 'Verilator', 'scenario expectations, monitor, port assertions'),
    ('Static', 'CDC structure, lint classes, parameter slices, SDC objects, synchronizer sources', 'env/scripts/check_*.py', 'Python', 'script rules'),
    ('Qualification', 'ability of the checks to fail', 'env/scripts/flip_audit.py, mutate.py, oracle_audit.py', 'Verilator', 'inverted expectations, injected faults')])
A('### 2.3 Principles')
A('- **Oracles.** Expected values are written in the Python generators from the specification. The AI agent that wrote them also wrote and fixed RTL, so they are not independent of the design (R-117; section 8.7).')
A('- **The tools judge.** A run passes only on the machine conditions of section 8.4.')
A('- **Fail before, pass after.** Bug fixes are re-injected as mutants (`verification/env/scripts/mutate.py`).')
A('- **Evidence is kept.** Each run folder keeps inputs, hashes, log, record and coverage.')
A('- **Budget.** One simulation job at a time; stop below 2 GiB free disk (%s).' % loc(RUN, 'STOP_FREE = '))
A('### 2.4 Method allocation')
L += table(['Feature group (specification)', 'Unit level', 'Block level', 'Reference model', 'Monitor or assertion checks', 'Status of the method'], [
    ('CSR map and APB access', '-', 't_dir_csr_regs, t_fi_csr_access', 'regs_usb2.json', 'a_apb', 'Measured'),
    ('Register crossing and CDC', 't_fml_cdc_xreg, tb_xreg', 't_dev_xreg_race, t_host_xreg_race', '-', 'static CDC check', 'Measured'),
    ('Packet engine, CRC, PID, gaps', 't_fml_crc', 't_dev_*, t_host_*', 'TB CRC functions', 'mon_usb, a_utmi_tx', 'Measured'),
    ('Device transfers, endpoints, DMA, SG', '-', 't_dev_enum_bulk_dma, t_dev_sg_dma, t_dev_iso_int_mix', '-', 'a_axim, a_axim_win', 'Measured'),
    ('Host channels, split, periodic, frame budget', '-', 't_host_*', '-', 'mon_usb, SOF checks', 'Measured'),
    ('Speed negotiation, suspend, LPM, reset, wake', '-', 't_dev_suspend_lpm_reset, t_host_susp_res, t_dir_clkstop', '-', 'a_phy_row, a_utmi_mode, a_susp_handoff', 'Measured'),
    ('AXI slave windows and DMA handshake', '-', 't_dev_axis_win, t_fi_axis_err, t_dev_axis_udf', '-', 'a_axis, a_dmareq', 'Measured'),
    ('ULPI PHY interface', '-', 't_dev_ulpi_traffic, t_host_ulpi_ocp, t_fi_ulpi_abort, t_ulpi_phyreg', 'ulpi_phy_bfm', 'a_ulpi_bus', 'Measured'),
    ('Interrupt, over-current, reset logic', 't_fml_ocp_irq_rst', 't_fi_ocp', '-', 'a_irq_level', 'Measured'),
    ('FIFO RAM parity and overflow', 't_fml_fifo', 't_fi_ram_parity, t_fi_xq_full', 'sram_fault.sv', '-', 'Measured'),
    ('Parameter and wrapper builds', 'tb_cfgchk', 't_dir_param_builds, t_dir_param_max, t_dev_pipe_equiv', '-', '-', 'Measured'),
    ('Interoperability, compliance', '-', '-', '-', '-', 'Not implemented')])
A('### 2.5 Goals that drive the environment')
L += table(['Goal', 'Value', 'Source'], [
    ('DUT interfaces and protocols', 'APB4, AXI4, UTMI+ 8/16, ULPI; device, host, dual', 'HDS section 6'), ('Reference model', 'Python scenario libraries; TB CRC functions', 'plan section 5'),
    ('Vertical reuse', 'not planned', 'plan'), ('Horizontal reuse', 'not planned', 'plan'), ('Configurations to cover', 'builds.json', 'plan section 2.1'),
    ('Expected number of testcases', '%d testlist names' % len(names), 'tests/usb20/testlist.csv'), ('Tools and licenses available', 'Verilator, SymbiYosys, Python; no UVM simulator', 'plan section 5'),
    ('Schedule and team skill', 'unknown', 'not stated')])
A('')
A('## 3. Environment options and the user\'s choice (R-249)')
A('### 3.1 Option summaries')
A('#### Option A: UVM layered environment')
A('```text\nsequences -> drivers -> DUT -> monitors -> scoreboard (UVM)\n```')
A('- Methodology: constrained random sequences and covergroups. Reused: none (no qualified VIP). New testcase: a sequence class and a test class.')
A('#### Option B: SystemVerilog BFM harness with Python scenario generators')
A('```text\ngen_*.py -> ops file -> harness interpreter -> BFMs -> DUT -> monitor and assertions\n```')
A('- Methodology: directed and seeded random scenarios. Reused: one harness for all wrappers. New testcase: one Python generator and one testlist row.')
A('#### Option C: Python (cocotb) testbench')
A('```text\ncocotb coroutines -> VPI -> DUT\n```')
A('- Methodology: Python drivers and scoreboard. Reused: none. New testcase: a Python test function.')
A('### 3.2 Comparison')
L += table(['Criterion', 'Option A', 'Option B', 'Option C'], [
    ('Reuse across tests', 'high', 'high', 'high'), ('Vertical reuse', 'high', 'low', 'medium'), ('Horizontal reuse', 'high', 'low', 'medium'),
    ('Effort per new testcase', 'medium', 'low', 'low'), ('Environment build effort', 'high', 'medium', 'medium'), ('Simulation speed', 'tool dependent', 'high', 'lower (VPI)'),
    ('Random and coverage support', 'full', 'seeded random; code coverage only', 'random; code coverage only'), ('Model integration', 'DPI', 'values written into the ops file', 'direct Python'),
    ('Debug', 'good', 'log with scenario line numbers', 'good'), ('Tools and licenses', 'UVM simulator, not available', 'Verilator, available', 'cocotb, not installed'),
    ('Learning curve', 'high', 'low', 'medium'), ('Main risk', 'cannot run', 'no functional covergroups', 'new dependency'), ('Fit for this DUT', 'good but not runnable', 'good', 'medium')])
A('### 3.3 Recommendation')
A('Option B, because it runs with the installed tools and one harness serves every wrapper.')
A('### 3.4 User\'s choice')
L += table(['Decision', 'Value'], [('Chosen option', 'B'), ('User\'s reason or own idea (verbatim)', 'recorded as: "SystemVerilog BFM harness on Verilator with an independent Python model, no UVM" (plan_signoff.md)'),
                                   ('Date and person', '2026-11-21, repository owner')])
A('')
A('## 4. Environment architecture')
A('### 4.1 Block diagrams')
A('![Figure 1 - Environment](dv_fig_env.svg)')
A('*Figure 1 - Environment: test layer, ops file, interpreter, BFMs, DUT boundary, monitor, assertions and coverage files, with the legend in the figure.*')
A('![Figure 2 - Testbench structure](dv_fig_tb.svg)')
A('*Figure 2 - Testbench structure: hierarchy of the top module of one build, where the test layer plugs in, with the legend in the figure.*')
A('One test instantiates one build: one testbench top with one DUT. CLK-PHY is 16.667 ns (33.333 ns for 16-bit UTMI+), CLK-BUS 10 ns and changeable by op CLK (%s, %s).'
  % (loc(TB, 'parameter real T_PHY'), loc(TB, '"CLK": begin')))
A('### 4.2 Layers')
L += table(['Layer', 'Contents', 'Changes when a new test is added?'], [('Test', 'tests/usb20/gen_*.py and a testlist row', 'Yes'),
    ('Scenario library', 'usb2lib.py, devlib.py, hostlib.py', 'Only for a new reusable scenario'), ('Environment', 'harness tasks, monitor, assertions, scripts', 'No (a new operation is an environment change)'),
    ('Interface and DUT wrapper', 'testbench top, clock and reset, build table', 'No')])
A('### 4.3 File map')
files = [('verification/env/tb/' + f, r) for f, r in (('tb_usb2_utmi_axim.sv', 'master harness: BFMs, monitor, assertions, interpreter'),
    ('tb_usb2_ulpi_axim.sv', 'generated ULPI variant'), ('tb_usb2_axis.sv', 'generated AXI-slave variant'), ('tb_usb2_ulpi_axis.sv', 'generated ULPI AXI-slave variant'),
    ('ulpi_phy_bfm.sv', 'ULPI PHY model'), ('tb_xreg.sv', 'unit test of the register crossing'), ('tb_cfgchk.sv', 'configuration check top'))]
files += [('verification/env/scripts/' + f, r) for f, r in (('build.py', 'builds one simulator executable'), ('rebuild_all.py', 'regenerates the variants and builds all'),
    ('run.py', 'runs one test and records it'), ('regress.py', 'runs the testlist'), ('run_builds.py', 'parameter builds'), ('merge_coverage.py', 'merged RTL code coverage'),
    ('flip_audit.py', 'expectation-inversion audit'), ('oracle_audit.py', 'negative controls'), ('mutate.py', 'injected-bug mutants'), ('priority_waves.py', 'ten waveforms'),
    ('make_report.py', 'verification report'), ('gen_dv_spec.py', 'this document'), ('gen_dv_figures.py', 'figures'))]
files += [('verification/tests/usb20/' + f, r) for f, r in (('usb2lib.py', 'scenario library'), ('devlib.py', 'device bring-up'), ('hostlib.py', 'host bring-up'), ('testlist.csv', 'the one testlist'))]
files += [('verification/models/reference_models/' + f, r) for f, r in (('sram_fault.sv', 'RAM model with parity fault'), ('usb2_crc.py', 'CRC reference (used by report scripts only)'))]
L += table(['File', 'Lines', 'Role'], [(f, nlines(f), r) for f, r in files])
A('Run targets: `rebuild_all.py` (builds), `regress.py full` (testlist), `merge_coverage.py` (coverage), `priority_waves.py` (waveforms).')
A('### 4.4 Configuration')
L += table(['Field, macro or define', 'Type and range', 'Default', 'Where it is set', 'Effect'], [
    ('ROLE', '0 device, 1 host, 2 dual', '0', 'builds.json', 'DUT role'), ('NUM_EP, NUM_HC', 'integers', '4, 4', 'builds.json', 'endpoint and channel count'),
    ('UTMI_W', '8 or 16', '8', 'builds.json', 'UTMI+ width and CLK-PHY period'), ('AXI_DATA_W', '32 or 64', '32', 'builds.json', 'AXI width'),
    ('FIFO_DEPTH', 'integer', '1024', 'builds.json', 'FIFO RAM'), ('SG_EN, LPM_EN, SPLIT_EN, PIPE', '0 or 1', '0', 'builds.json', 'optional features and pipelines'),
    ('TSCALE', 'integer', '256', 'builds.json', 'divides the long protocol timers'), ('VLSIT_COVERAGE', 'environment variable', 'unset', 'shell', 'builds with Verilator coverage'),
    ('+ops +out +seed', 'plusargs', '-', 'run.py', 'scenario, output folder, seed'), ('nc_dead, nc_silent, nc_data, nc_mem, stop1', 'plusargs', 'off', 'oracle_audit.py', 'negative controls')])
A('### 4.5 Directory layout')
A('```text\nverification/\n  docs/    plan, vplan, bugs, report, this document\n  env/     tb, formal, scripts, env (builds.json, budget)\n  tests/   usb20 (generators), ops, mutants\n  models/  reference_models\n  sim/     runs r*, builds, coverage (not in git)\n```')
A('')
A('## 5. Component description')


def comp(n, title, path, purpose, params, ports, clocks, behaviour, api, diag, obs, lim):
    A('### 5.%d %s' % (n, title))
    A('`%s`' % path)
    for h, v in (('Purpose', purpose), ('Parameters and defines', params), ('Ports or interface', ports), ('Clocks and reset', clocks), ('Behaviour', behaviour)):
        A('**%s.** %s' % (h, v))
        A('')
    A('**API (tasks, functions, knobs).**')
    A('')
    L.extend(table(['Call or knob', 'What it does'], api))
    A('')
    for h, v in (('Internal diagram', diag), ('Observations that are not checks', obs), ('Limitations', lim)):
        A('**%s.** %s' % (h, v))
        A('')


comp(1, 'operation interpreter: runs the scenario and judges it', TB, 'Executes the ops file and counts checks and errors.',
     'ROLE, NUM_EP, ... (%s)' % loc(TB, 'parameter int ROLE'), 'plusargs +ops, +out', 'drives rst_n; waits on clk_phy and clk_bus', 'One operation per line (%s); unknown operation fails the run.' % loc(TB, 'unknown operation'),
     [('R / RS / RANY', 'APB read compare'), ('P / WP', 'poll a register or pins with a time limit'), ('XH XD XDB XQ XT XC XK XS XN', 'expect or forbid a packet'), ('MW / MC', 'write and compare memory'), ('GAP, FSC, TC, SOF*', 'timing windows'), ('CHK id', 'checkpoint: fails when it runs no check (%s)' % loc(TB, 'executed no check'))],
     'Figure 2.', 'ACTIVITY lines and CHKEXEC are printed and not part of the verdict.', 'A wait (P, WP) that is already true passes at once, so it does not show that an event was not early.')
comp(2, 'apb_bfm: APB4 master', TB, 'One APB transfer per call.', 'none', 'APB4 pins', 'clk_bus', 'Setup and access phase, waits for PREADY (%s).' % loc(TB, 'task automatic apb_xfer'),
     [('apb_xfer(wr, addr, data, strb, prot)', 'transfer; a_apb fails after 200 cycles without PREADY')], 'Not needed: one task.', 'none', 'No back-to-back transfers; no random wait states of the master.')
comp(3, 'usb_phy_bfm: UTMI+ receive side and line state', TB, 'Sends packets and pin states to the DUT.', 'UTMI_W, ipg', 'UTMI+ receive, line state, VBUS pins', 'clk_phy; models the PHY clock stop',
     'phy_send (%s); SOF keep-alive; PHY clock model (%s).' % (loc(TB, 'task automatic phy_send('), loc(TB, 'PHY clock model of UTMI+')),
     [('TK DT HS RAW RXH', 'token, data, handshake, raw bytes, stuck PHY'), ('PIN, LS, LSR', 'pins and line state')], 'Not needed.', 'none',
     'Digital model of the PHY written by the same author as the RTL changes; no analog behaviour.')
comp(4, 'ulpi_phy_bfm: ULPI 1.1 PHY', 'verification/env/tb/ulpi_phy_bfm.sv', 'Converts ULPI to the virtual UTMI+ of the harness.', 'nxt_low_pct, abort_req', 'DIR, NXT, STP, DATA', 'clk_phy',
     'TX command, register access, RX CMD, DIR turn-around (%s).' % loc('verification/env/tb/ulpi_phy_bfm.sv', 'typedef enum {S_IDLE'),
     [('n_chk, n_viol', 'a_ulpi_bus rule counters'), ('abort_req, abort_after', 'abort injection')], 'Not needed: one state machine, listed in the file.', 'register read and write counts', '8-bit SDR only.')
comp(5, 'axi_mem_model: AXI4 subordinate memory', TB, '1 MB memory with error and back-pressure injection.', 'AXI_DATA_W', 'AXI4', 'clk_bus', 'Write and read state machines (%s).' % loc(TB, 'typedef enum {WIDLE'),
     [('AXE', 'error response on the n-th burst'), ('BP', 'back-pressure percentage'), ('a_axim', 'burst rules and stability'), ('WIN', 'a_axim_win window')], 'Not needed.', 'none', 'One outstanding burst per direction is accepted at a time.')
comp(6, 'mon_usb: packets from the DUT', TB, 'Captures every transmitted packet.', 'keep_sof', 'UTMI+ transmit', 'clk_phy', 'SOF packets are checked here; others are queued (%s). A packet left in the queue at the end fails the run (%s).' % (loc(TB, 'SOF: checked here'), loc(TB, 'unexpected packet(s)')),
     [('get_pkt(timeout)', 'next packet and its gap')], 'Not needed.', 'sof_min and sof_max are printed only.', 'Op FLUSH discards packets that no check looked at.')
comp(7, 'pin checkers: a_utmi_w16, a_utmi_mode, a_phy_row', TB, 'Port rules checked every cycle.', 'UTMI_W', 'mode pins', 'clk_phy', 'See %s and %s.' % (loc(TB, 'a_utmi_w16: the width pins'), loc(TB, 'function automatic bit phy_row_ok')),
     [('a_fail(id, text)', 'counts an error')], 'Not needed.', 'activity counters', 'Rows accepted by a_phy_row come from the ULPI table as read by the AI agent.')
comp(8, 'a_irq_level and a_susp_handoff: white-box checkers', TB, 'Check the interrupt level and the wake hand-off.', 'none', 'internal signals of u_irq and u_utmilp', 'clk_bus',
     'Read hierarchical DUT signals (%s, %s).' % (loc(TB, 'dut.u_core.u_regs.u_irq.i_raw'), loc(TB, 'u_utmilp.reg_wake &&')),
     [('XWAKE', 'exact number of wakes')], 'Not needed.', 'handoff counts', 'Not independent of the RTL: they use its internal signals.')
comp(9, 'run.py: runner and verdict', RUN, 'Runs one test in a fresh folder.', 'STOP_FREE', 'command line', '-', 'PASS needs the RESULT line with PASS, zero errors and exit code 0 (%s).' % loc(RUN, "ok = bool(m) and m.group(1) == 'PASS'"),
     [('sim / formal / static', 'three kinds of run')], 'Not needed.', 'resource use', 'Does not check a minimum number of checks.')
comp(10, 'usb2lib.py: scenario library with devlib and hostlib', 'verification/tests/usb20/usb2lib.py', 'Builds ops files from register names and protocol rules.', 'seed', 'regs_usb2.json', '-', 'Class Scn (%s).' % loc('verification/tests/usb20/usb2lib.py', 'class Scn'),
     [('w, r, poll', 'register operations by field name'), ('token, data, xh, xd', 'packets')], 'Not needed.', 'op RP prints a register without checking it.', 'Expected values are written by the test author; nothing proves them against the standard except review.')
comp(11, 'merge_coverage.py: RTL code coverage', 'verification/env/scripts/merge_coverage.py', 'Merges coverage.dat of passing runs by RTL source point.', '--since', 'coverage.dat', '-', 'A point is covered when any build hit it; no exclusion.',
     [('code_coverage.md, _miss.csv', 'totals, per file, uncovered points')], 'Not needed.', 'none', 'Code coverage shows execution, not checking. No functional covergroups exist. Toggle: Verilator 5.053 gives wrong hits for signals wider than 64 bits, so build.py compiles a corrected copy of verilated_cov.h (fix_toggle_header) and sets --coverage-max-width 65536. const_bits.py lists constant bits; the user approved their exclusion from the toggle figure on 2026-12-09 for the list recorded by SHA-256 in coverage_exclusion_approval.json, and the raw figure is reported next to it (verification_report.md section 6).')
comp(12, 'sram_fault.sv: RAM model with fault injection', 'verification/models/reference_models/sram_fault.sv', 'Replaces the FIFO RAM cell to flip one bit.', '+par_nth, +par_bit', 'RAM cell ports', 'cell clocks', 'Inverts one bit of one read.',
     [('+par_nth=N', 'which read is corrupted')], 'Not needed.', 'none', 'One single-bit fault per run.')
A('## 6. Methodology and reuse design')
A('### 6.1 Methodology')
for s in ['Stimulus layering: register and packet operations, then bring-up sequences (devlib, hostlib), then the scenario.', 'Mix: mostly directed; seeded random tests (t_rand_*); fault injection (t_fi_*).',
          'Model coupling: expected values are written offline into the ops file.', 'Formal share: CRC, FIFO invariants, over-current, interrupt and reset logic (bounded).',
          'Reset in traffic: t_dir_reset_midxfer; clock ratios: t_dir_clk_ratio; PHY clock stop: t_dir_clkstop.', 'End of test: op END; watchdog op WD (%s).' % loc(TB, 'watchdog timeout'),
          'Error injection: AXE, TK/DT crc flip, RAW rxerror, pins, sram_fault; no force on DUT signals.']:
    A('- ' + s)
A('### 6.2 Reuse design')
L += table(['Mechanism', 'How it is used here'], [('Parameterized harness', 'builds.json parameters'), ('Configuration', 'build name in the testlist'), ('Scenario API', 'usb2lib.Scn'),
                                               ('Variants', 'ULPI and AXI-slave testbenches generated from the master harness'), ('Passive mode', 'not implemented'), ('Generators', 'gen_*_tb.py, gen_*.py')])
A('')
A('Reuse target: a new testcase changes only the test layer.')
A('')
L += table(['Test', 'Environment change needed', 'Reason', 'Moved into'], [('t_dir_clkstop', 'ops PCLKA, PCLKD, XWAKE', 'PHY clock stop and wake', 'harness'),
                                                             ('t_dir_all_ep', 'plusarg +mem_alias', 'DMA addresses above the 1 MB memory model; op WIN still checks the upper bits', 'harness')])
A('')
A('## 7. How to write a test')
A('### 7.1 File template')
A('```python\n"""t_NAME: one line.\n\nTest ID and title: t_NAME - title\nPriority and rationale: P1, the defect it would let through\nPurpose: behaviour and why it matters\nRequirements and features: REQ-FUNC-001\nDUT configuration and preconditions: build dev_utmi8_axim\nSoftware flow:\n  1. register sequence\nStimulus: packets and pins\nFunctional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):\n  XXX-ONE | REQ-FUNC-001 | trigger | expected value | TB R | 400 polls | other value\nExpected outcome: result\nDefect/fault targeted: defect\nChecker/oracle: source of the expected values\nReproducibility: python env/scripts/regress.py full t_NAME\nWaveform: N/A with the reason\nEvidence: runs in sim/index.csv\nChecks: the checkpoint table above (five or more)\nOracle: specification clause, never a DUT waveform\nDefect: the RTL fault the test detects\nReplay: python env/scripts/regress.py full t_NAME\n"""\nimport sys\nfrom usb2lib import *\nfrom devlib import *\n\ns = Scn(\'name\', seed=int(sys.argv[1]))\ndev_bringup(s)\ns.chk(\'XXX-ONE\')\ns.r(\'version\', major=1, minor=0)\nprint(s.save(\'ops/name_s%d.ops\' % int(sys.argv[1])))\n```')
A('### 7.2 Build-time configuration')
L += table(['Macro, define or plusarg', 'Where', 'Effect'], [('-G parameters', 'builds.json', 'DUT configuration'), ('VLSIT_TB_TRACE', 'build.py --trace', 'waveform dump with +vcd'), ('VLSIT_SYNTHESIS', 'run_builds.py', 'configuration check without $error'), ('VLSIT_COVERAGE', 'environment', 'coverage instrumentation')])
A('### 7.3 Environment API')
L += table(['Call', 'Purpose'], [('s.chk(id)', 'starts a checkpoint; it fails if it runs no check'), ('s.r(reg, fields)', 'read and compare the named fields'), ('s.poll(reg, tries, fields)', 'poll with a limit'), ('s.token / s.data / s.xh / s.xd', 'send and expect packets'), ('s.xp / s.wp', 'compare or wait for pins')])
A('### 7.4 Rules for a test')
for i, r in enumerate(['Every expected value is checked by a check operation; a printed read (RP) is not a check.', 'Expected values come from the specification or the standard, never from a DUT waveform.',
                       'No mask of 0 and no window that cannot be violated (the flip audit lists them).', 'Every deliberate protocol violation is part of the header stimulus.',
                       'No force or deposit on DUT signals.', 'Register the test in testlist.csv with tier and seeds.', 'Check a new test with flip_audit.py --only t_NAME.'], 1):
    A('%d. %s' % (i, r))
A('### 7.5 Worked example')
A('Over-current with power state (tests/usb20/gen_fi_ocp.py), a combined register and pin test:')
A('```python\ns.chk(\'FOC-ON\')            # power follows software\n# write hport oc_en and vbus_drv, then wait for the power pins\ns.chk(\'FOC-TRIP\')          # 16 low cycles of the over-current input switch the power off\n# drive the pin, wait for the pins, read oc_act, poll irq_raw.ocur\n```')
A('### 7.6 Running a test')
A('```powershell\npython env/scripts/regress.py full t_fi_ocp\n```')
A('```powershell\npython env/scripts/regress.py full\n```')
A('The runner prints one line per run (run folder, test, verdict); run folders are written under `verification/sim`.')
A('### 7.7 Review checklist for a new or changed test')
L += table(['#', 'Question'], list(enumerate(['Does the header state purpose, configuration, flow, checks, oracle, defect and replay?', 'Does every header checkpoint have a check operation?',
    'Are expected values traceable to the specification?', 'Would the test fail with the targeted defect (mutant)?', 'Is every FLUSH justified?', 'Does the log show zero failures and a meaningful check count?', 'Is it registered in testlist.csv?'], 1)))
A('')
A('## 8. How correctness is ensured')
A('### 8.1 Oracles')
L += table(['Oracle', 'Source of the expected behaviour', 'What it reads', 'What it detects', 'What it cannot detect'], [
    ('Scenario checks', 'specification, CSR description', 'registers, pins, memory, packets', 'wrong values and missing packets', 'anything no operation checks; a wrong expectation written by the author'),
    ('mon_usb', 'USB 2.0 packet format', 'UTMI+ transmit', 'unexpected packets, SOF CRC', 'packets discarded by FLUSH; electrical errors'),
    ('Port assertions', 'APB4, AXI4, UTMI+, ULPI rules', 'ports', 'protocol rule violations', 'rules not written; AXI ordering across IDs'),
    ('White-box checkers', 'DEC-049, interrupt rule', 'internal signals', 'wrong interrupt level, wake release', 'errors that the internal signal itself hides'),
    ('Formal', 'harness assertions', 'module ports', 'bounded counterexamples', 'behaviour beyond the bound or assumed away'),
    ('Static checks', 'project CDC and lint rules', 'RTL and SDC text', 'structural violations', 'dynamic CDC failures; timing')])
A('### 8.2 Qualification of the oracles')
mut = []
mp = os.path.join(P.COV, 'mutation_report.md')
if os.path.exists(mp):
    mut = [ln for ln in open(mp).read().split('\n') if re.match(r'^\| M\d', ln)]
nk = sum(1 for ln in mut if 'killed' in ln.lower())
L += table(['Oracle part', 'Qualification', 'Result and date'], [
    ('Scenario checks', 'flip audit: every invertible expectation inverted', '%d of %d detected, %d undetected, %d not run; %d checks cannot be inverted (waits, no-packet checks, counts) (sim/flip_audit.csv, %s)' % (fl['detected'], fl['flipped_checks'], fl['undetected'], fl['not_run'], fl['static_flags'], DATE)),
    ('Tests as a whole', 'injected bugs (mutate.py)', '%d of %d mutants killed (sim/coverage/mutation_report.md)' % (nk, len(mut)) if mut else 'not run in this campaign'),
    ('Formal harnesses', 'cover tasks reach the checked states', 'part of each formal run'),
    ('White-box and port assertions', 'known-bad inputs', 'not run separately')])
A('')
A('### 8.3 Allowance rule')
A('No allowance mechanism: a port assertion or monitor failure fails the run. Deliberate errors are driven toward the DUT, not tolerated from it.')
A('### 8.4 Pass rule')
A('A simulation run passes when the log has `RESULT PASS checks=N errors=0` and the exit code is 0 (%s). The harness prints PASS only with `errors == 0` and `checks > 0` (%s). A formal run passes when every task passes and every cover is reached; a static run when the script exits 0. A suite passes when every run passes.'
  % (loc(RUN, "ok = bool(m) and m.group(1) == 'PASS'"), loc(TB, 'errors == 0 && checks > 0')))
A('### 8.5 Evidence and reproducibility')
A('Each run folder keeps `run_record.json` (commands, input hashes, tool versions, seed, verdict), `sim.log`, `bins.txt`, `coverage.dat`, `resource_usage.json` and the ops file. `verification/sim` is not under git, so the evidence exists only on this machine.')
A('### 8.6 Fail-before / pass-after for bug fixes')
A('The mutants of `verification/env/scripts/mutate.py` re-inject fixed bugs; the intended test must fail on the mutant.')
A('### 8.7 Residual risk of the method')
for s in ['One AI agent wrote RTL fixes, scenarios and checkers; a shared misreading of the specification passes.', 'Coverage bins in bins.txt are scenario markers, not measured functional coverage.', 'No engineer has reviewed the testcases of this campaign; the engineer findings of 2026-11-27 are not yet entered (INTEGRITY HOLD in verification_report.md).']:
    A('- ' + s)
A('')
A('## 9. Test inventory')
A('"Result" counts the last run of each build and scenario since r%04d. "Checks" is the number of checkpoint rows in the test header.' % since)
A('')
L += table(['Test (build options)', 'Scenario IDs', 'Purpose', 'Checks listed in the header', 'Requirements', 'Environment parts', 'Disturbance or injection', 'Waveform', 'Result and date'], inv)
A('')
A('## 10. Results')
A('### 10.1 Summary')
L += table(['Campaign', 'Date', 'Tests or rows', 'Pass', 'Fail', 'Not evidenced'], [
    ('regression with coverage, runs since r%04d (verification/sim/index.csv)' % since, DATE, '%d testlist names, %d final runs' % (len(names), len(final)), npass, nfail, nnone)])
A('### 10.2 Failing tests')
L += table(['Test', 'First failure line', 'Checker', 'Triage status'], fails or [('none', '-', '-', '-')])
A('')
A('## 11. Coverage and assertion status')
L += table(['Kind', 'Status', 'Evidence'], [
    ('Code coverage: line', pct('line'), 'sim/coverage/code_coverage.md'), ('Code coverage: branch', pct('branch'), 'sim/coverage/code_coverage.md'),
    ('Code coverage: toggle', pct('toggle'), 'sim/coverage/code_coverage.md'), ('Code coverage: expression', pct('expr'), 'sim/coverage/code_coverage.md'),
    ('Functional coverage', 'not implemented (no covergroups; bins.txt are markers)', 'tests/usb20'), ('Assertions', 'procedural checkers of section 5, active in every run', 'sim.log ACTIVITY lines'),
    ('Requirement coverage', 'traced in plan_vplan.csv; closure not assessed (no closure contract)', 'docs/plan_vplan.csv')])
A('')
A('## 12. Known gaps and inconsistencies')
A('### 12.1 Inconsistencies between files')
for i, s in enumerate([
    'The harness header says it reads only DUT ports (%s); it also reads internal signals (%s).' % (loc(TB, 'The harness reads only DUT ports'), loc(TB, 'dut.u_core.u_regs.u_irq.i_raw')),
    'The plan and the user choice name an independent Python model; no test uses `models/reference_models/usb2_crc.py` (only mutate.py and make_report.py name it); the CRC of the scenarios is computed in the testbench (%s).' % loc(TB, 'function automatic [4:0] crc5_field'),
    'Fixed on %s: `gen_dir_csr_regs.py` read the version register with mask 0, and `gen_dev_axis_udf.py` had a pin check with mask 0 (both found by the flip audit).' % DATE,
    'The design issue of this document was never written before the environment (R-248); this is the first issue and it is as-built.'], 1):
    A('%d. %s' % (i, s))
A('### 12.2 Gaps of the method')
L += table(['#', 'Gap', 'Effect'], [('G1', 'no independent engineer review', 'a wrong expectation can pass'), ('G2', 'no functional covergroups', 'combinations of conditions are not measured'),
    ('G3', 'waits and no-packet checks are not qualified by the flip audit', 'an early or vacuous wait is not seen'), ('G4', 'no CDC/RDC tool, no gate-level, no STA', 'dynamic crossing and timing failures'),
    ('G5', 'no interoperability test', 'behaviour with real hosts and devices is unknown'), ('G6', 'PHY models written by the author of the RTL changes', 'a wrong PHY assumption passes')])
A('')
A('## 13. Risks, open questions and recommendations')
L += table(['Item', 'Risk, question or recommendation', 'Options', 'Owner'], [
    ('1', 'Enter the review findings of 2026-11-27 in testcase_review.csv and triage them', '-', 'verification engineer'),
    ('2', 'Derive the expected values of the highest-risk tests from the specification by a person who has not seen the RTL', '-', 'verification engineer'),
    ('3', 'Add functional coverage (covergroups) for transfer type, speed, error and handshake crosses', 'covergroups or a Python collector', 'verification'),
    ('4', 'Run CDC/RDC and STA with real tools', '-', 'integrator'), ('5', 'TBD-018 AutoResume of the PHY', 'keep default or write 0', 'designer')])
A('')
A('## 14. Approval')
L += table(['Issue', 'Version', 'Reviewer (name, role)', 'Date', 'Disposition', 'Comments'], [('as-built', '0.1', 'not assigned', 'not reviewed', 'pending', '-')])
A('')
A('## Appendix A - Reproduction')
A('Run from the `verification` folder.')
for c in ['VLSIT_COVERAGE=1 python env/scripts/rebuild_all.py', 'python env/scripts/regress.py full', 'python env/scripts/merge_coverage.py --since r%04d' % since, 'python env/scripts/const_bits.py --since r%04d' % since,
          'python env/scripts/flip_audit.py', 'python env/scripts/priority_waves.py', 'python env/scripts/gen_dv_spec.py --since r%04d' % since]:
    if c.startswith('VLSIT'):
        A('```powershell\n$env:VLSIT_COVERAGE=1; python env/scripts/rebuild_all.py\n```')
    else:
        A('```powershell\n%s\n```' % c)
open(os.path.join(P.DOCS, 'dv_spec.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print('wrote docs/dv_spec.md: tests %d pass %d fail %d not run %d' % (len(names), npass, nfail, nnone))
