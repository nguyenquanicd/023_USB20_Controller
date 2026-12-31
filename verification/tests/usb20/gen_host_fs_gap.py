"""t_host_fs_gap: inter-packet gap of the host in full and low speed with real bit timing (argument fs or ls).

Test ID and title: t_host_fs_gap (TEST-067) - at least 2 bit times of J before each packet of the host
Priority and rationale: P1. Before BUG-093 the data packet started while the PHY still sent the token (review report 2026-12-30 PB-06).
Purpose: every packet of the host starts at least 2 bit times after the EOP of the last packet of any side, and a handshake at most 7.5 bit times after it.
Requirements and features: REQ-FUNC-014; USB 2.0 7.1.18; DEC-075; features host_engine, port_reset.
DUT configuration and preconditions: real-timer builds host_utmi8_axim_ts1 (ts1) and host_utmi16_axim_ts1 (ts1 w16); port enabled at full or low speed.
Software flow:
  1. Bring-up at the requested speed; SOF (full speed) or keep-alive (low speed) enabled.
  2. SETUP transaction.
  3. OUT transfer of 20 packets (low speed: 3), so that SOF packets fall between the transactions.
  4. IN transfer of 3 packets; memory compare.
Stimulus: serial PHY model of the harness (op FSP): SYNC, NRZI data with stuffed bits and EOP on LineState, one TXReady per byte; random payloads.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  HFG-SETUP | REQ-FUNC-014 | SETUP token | DATA0 after the EOP and 2 bit times | TB XT, XD, a_fs_gap | 120000 CLK-PHY | gap too short, packet lost
  HFG-OUT | REQ-FUNC-014 | OUT transfer with SOF between | each packet after 2 bit times of J, toggle correct | TB XT, XD, a_fs_gap | 120000 CLK-PHY | gap too short, wrong data
  HFG-IN | REQ-FUNC-014 | data of the device | ACK 2 to 7.5 bit times after the EOP, data in memory | TB XH, MC, a_fs_gap | 120000 CLK-PHY | gap too short, ACK late
  HFG-ALL | REQ-FUNC-014 | end of the test | number of packets, smallest gap and slowest handshake in the limits | TB FSC | none | the model measured nothing or a limit is broken
Shared checkpoints also reached (full speed): HBU-VER, HBU-CONN, HBU-RSTDRV, HBU-RST50, HBU-RECOV.
Expected outcome: all transactions complete with correct data and legal gaps.
Known gaps (not checked, so not claimed): the ULPI builds; the time from TXValid to the first bit on the line belongs to the PHY and only adds to the gap.
Defect/fault targeted: BUG-093; mutants M65, M66 and M68.
Checker/oracle: serial line model of the harness, independent of the DUT; payload bytes chosen by the script.
Reproducibility: cd tests/usb20; python gen_host_fs_gap.py 1 fs ts1; from verification: python env/scripts/regress.py full t_host_fs_gap
Waveform: none (not in the R-283 list).
Evidence: runs of t_host_fs_gap in sim/index.csv; BUG-093 of docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys
from hostlib import *
from usb2lib import TS, W

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
ls = 'ls' in sys.argv
s = Scn('host_fs_gap_' + ('ls' if ls else 'fs'), seed=seed)
assert TS == 1
s.emit('WD', 900000)
if ls:
    host_ls_bringup(s)
else:
    assert host_bringup(s, hs=False) == 'fs'
M, SPD, N = (8, 2, 3) if ls else (64, 1, 20)
TYP, EO, EI = (CTRL, 0, 0) if ls else (BULK, 2, 3)          # low speed has no bulk endpoints
T4 = TMO * 4
s.fsp(SPD, 2)

s.chk('HFG-SETUP')
st = s.rnd(8)
s.mw(0x1000, st)
hc_program(s, 0, 0, 0, 0, CTRL, M, 8, 1, 0x1000, pid=0, setup=1, speed=SPD)
s.xt(SETUP, 0, 0, T4)
s.xd(DATA0, st, tmo=T4)
s.hs(ACK)
s.poll('hc_int', 0, tries=4000, done=1)
s.wraw('hc_int', 0, 0xFFFFFFFF)

s.chk('HFG-OUT')
out = [s.rnd(M) for _ in range(N)]
s.mw(0x2000, sum(out, []))
hc_program(s, 1, 0, EO, 0, TYP, M, N * M, N, 0x2000, pid=0, speed=SPD)
for i in range(N):
    s.xt(OUT, 0, EO, T4)
    s.xd(DATA1 if i & 1 else DATA0, out[i], tmo=T4)
    s.hs(ACK)
s.poll('hc_int', 1, tries=4000, done=1)

s.chk('HFG-IN')
inp = [s.rnd(M) for _ in range(3)]
hc_program(s, 2, 0, EI, 1, TYP, M, 3 * M, 3, 0x4000, pid=0, speed=SPD)
for i in range(3):
    s.xt(IN, 0, EI, T4)
    s.data(DATA1 if i & 1 else DATA0, inp[i])
    s.xh(ACK, T4)
s.poll('hc_int', 2, tries=4000, done=1)
s.mc(0x4000, sum(inp, []))

s.chk('HFG-ALL')
s.fsc(8 + 2 * N, 200, 750)
print(s.save('ops/host_fs_gap_%s%s_s%d.ops' % ('ls' if ls else 'fs', '_w16' if W == 16 else '', seed)))
