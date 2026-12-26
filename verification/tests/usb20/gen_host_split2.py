"""t_host_split2: split transactions, answers that restart the transfer and microframe rules.

Test ID and title: t_host_split2 - OUT data kept until the complete-split is acknowledged, periodic microframe rules (TEST-061)
Priority and rationale: P1. Before BUG-079 OUT data was lost when the hub answered the complete-split with NAK or ERR, and periodic splits
  ignored the position in the frame (review PB-23, PB-24, PB-25, PB-32).
Purpose: show that no OUT packet is lost or sent twice, that NAK and ERR restart with a start-split, that the host sends no handshake after
  complete-split IN data, that S and E follow xact_pos, and that periodic splits keep to the allowed microframes.
Requirements and features: REQ-FUNC-017, REQ-FUNC-038, REQ-FUNC-039; USB 2.0 chapter 11; DEC-070; feature split.
DUT configuration and preconditions: build host_utmi8_axim_ts16 (SPLIT_EN 1); bring-up at high speed; hub address 2, port 3, full-speed
  device address 5; endpoint number = channel number. One case per run (out, in, pos, uf, isonyet).
Software flow:
  1. Program hc_spl and one channel (interval 1 for the periodic types), enable it; cases uf: first wait for hsts to show the microframe.
  2. The script plays the hub; poll and read hc_int, compare the memory for IN, clear hc_int.
Stimulus: out: bulk and interrupt OUT with NAK, with ERR, and with two packets and NYET and NAK in between. in: bulk IN with NAK, then data;
  interrupt IN with data. pos: isochronous OUT with xact_pos 0 to 3. uf: channels enabled in microframes 6 and 5; complete-splits answered
  NYET after a start-split in microframe 5 and in another one. isonyet: isochronous IN with NYET only.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  HS2-OUT | REQ-FUNC-039 | OUT complete-split answered NAK or ERR | start-split with the same data and PID, then done | TB XS, XT, XD, P, R | 30000 CLK-PHY | data lost, doubled or complete-split repeated
  HS2-IN | REQ-FUNC-039 | bulk IN complete-split answered NAK; data after a complete-split | new start-split; no packet of the host after the data | TB XS, XT | 30000 CLK-PHY | complete-split repeated or a handshake sent
  HS2-POS | REQ-FUNC-017, 038 | isochronous OUT, xact_pos 0 to 3 | S and E: middle 0 0, end 0 1, begin 1 0, all 1 1 | TB XS | 30000 CLK-PHY | wrong bits
  HS2-UF | REQ-FUNC-038 | channel enabled in microframe 6 or 5 | start-split in the next frame or in microframe 5; first complete-split two SOF later; two complete-splits after microframe 5, else three | TB XS, XT, SOFD | 30000 CLK-PHY | split in a wrong microframe or wrong number
  HS2-ISO | REQ-FUNC-038 | three NYET for isochronous IN | done and iso_inc, then nothing for four microframes | TB P, R, XN | 900 polls | the start-split repeated
  HPS-DONE | REQ-FUNC-038, 039 | last answer of the hub | done, flags as the answers demand; memory equal to the data for IN | TB P, R, MC | 900 polls | flag or data wrong
Expected outcome: every transfer ends with the data transferred once.
Defect/fault targeted: BUG-079.
Checker/oracle: token layout of USB 2.0 8.4.2.2 and the split rules of DEC-070 in this script; harness XS/XT/XD/SOFD/XN/P/R/MC.
Not checked: MDATA, isochronous OUT of more than 188 bytes per microframe, split transactions over ULPI and 16-bit UTMI+.
Reproducibility: python env/scripts/regress.py full t_host_split2 (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_host_split2 in sim/index.csv; BUG-079 of docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys
from hostlib import *

seed = int(sys.argv[1]); CASE = sys.argv[2]
HUB, PORT, DEV = 2, 3, 5
ALL = dict(done=1, ch_halt=1, timeout=1, nak=1, nyet=1, stall=1, ack=1, xact_err=1, babble=1, tog_err=1, frm_ovr=1, poll_miss=1, iso_inc=1)
s = Scn('host_split2_' + CASE, seed=seed)
s.emit('WD', 900000)
host_bringup(s)
s.wait(max(3000, us(500)))


class Split:
    """One split channel seen from the hub."""
    def __init__(x, ch, typ, dirin, n, pos=0, tot=0):
        x.ch, x.dirin, x.n, x.et = ch, dirin, n, {ISO: 1, BULK: 2, INTR: 3}[typ]
        x.a = 0x1000 + 0x100 * ch; x.d = s.rnd(tot or n); x.ep = ch; x.pos = pos
        s.mw(x.a, [0] * len(x.d) if dirin else x.d)
        s.w('hc_spl', ch, hub_addr=HUB, port_addr=PORT, xact_pos=pos, comp_split=0, split_en=1)
        per = {} if typ == BULK else dict(poll_en=1, poll_rep=0, interval=1)
        hc_program(s, ch, DEV, x.ep, dirin, typ, n, len(x.d), max(1, len(x.d) // n), x.a, pid=0, speed=1, **per)
    def tok(x, sc):
        s.xs(HUB, sc, PORT, *((x.pos >> 1, x.pos & 1) if x.et == 1 and not x.dirin else (0, 0)), x.et, TMO); s.xt(IN if x.dirin else OUT, DEV, x.ep, 3000)
    def ss(x, k=0):
        x.tok(0)
        if not x.dirin: s.xd((DATA0, DATA1)[k & 1], x.d[k * x.n:(k + 1) * x.n], tmo=3000)
        if x.et == 2: s.wait(8); s.hs(ACK)
        s.emit('SOFM')
    def cs(x, first=False):
        x.tok(1); s.emit('SOFD', *((2, 2) if first and x.et != 2 else (1, 1))); s.emit('SOFM'); s.wait(8)
    def good(x, err=0):
        if x.dirin: s.data(DATA0, x.d)
        elif x.et != 1: s.hs(ACK)
        s.chk('HPS-DONE')
        s.poll('hc_int', x.ch, tries=900, done=1)
        s.r('hc_int', x.ch, done=1, ch_halt=0, timeout=0, xact_err=err, iso_inc=0)
        if x.dirin: s.idle_bus(600); s.mc(x.a, x.d)
        s.w1c('hc_int', x.ch, **ALL)


def outagain(ch, typ, n, ans):
    x = Split(ch, typ, 0, n); s.chk('HS2-OUT'); x.ss(); x.cs(True); s.hs(ans); x.ss(); x.cs(True); x.good(int(ans == ERR))   # xact_err reports each ERR


if CASE == 'out':                                    # OUT data sent again after NAK and ERR
    outagain(3, BULK, 64, NAK); outagain(4, BULK, 64, ERR); outagain(5, INTR, 8, NAK); outagain(6, INTR, 8, ERR)
    # two OUT packets, NYET and NAK in between: none lost, none doubled
    x = Split(3, BULK, 0, 64, tot=128); x.ss(0); x.cs(True); s.hs(NYET); x.cs(); s.hs(ACK)
    x.ss(1); x.cs(True); s.hs(NAK); x.ss(1); x.cs(True); x.good()
    x = Split(4, INTR, 0, 8, tot=16); x.ss(0); x.cs(True); s.hs(NYET); x.cs(); s.hs(ACK); x.ss(1); x.cs(True); x.good()
elif CASE == 'in':                                   # bulk IN: NAK restarts, no ACK after the data; interrupt IN: no ACK
    s.chk('HS2-IN'); x = Split(3, BULK, 1, 64); x.ss(); x.cs(True); s.hs(NAK); x.ss(); x.cs(True); x.good()
    x = Split(4, INTR, 1, 8); x.ss(); x.cs(True); x.good()
elif CASE == 'pos':                                  # S and E of an isochronous OUT
    s.chk('HS2-POS')
    for k in range(4): x = Split(3 + k, ISO, 0, 64, pos=k); x.ss(); x.good()
elif CASE == 'uf':                                   # no periodic start-split in microframes 6 and 7
    s.chk('HS2-UF')
    for k, u in enumerate((6, 5, 6)):
        s.emit('P', addr('hsts'), u << 16, 7 << 16, 900)
        x = Split(3 + k, INTR if k < 2 else ISO, 1, 8); s.emit('SOFM'); x.tok(0); s.emit('SOFD', *((1, 2) if u == 6 else (0, 3))); s.emit('SOFM'); x.cs(True); x.good()
    # start-split in microframe 5: two complete-splits, else three
    for k, (u, typ) in enumerate(((5, INTR), (1, INTR), (5, ISO))):
        s.emit('P', addr('hsts'), u << 16, 7 << 16, 900)
        x = Split(3 + k, typ, 1, 8 if typ == INTR else 64); x.ss()
        for j in range(2 if u == 5 else 3): x.cs(j == 0); s.hs(NYET)
        if typ == INTR: x.ss(); x.cs(True); x.good()
        else: s.poll('hc_int', x.ch, tries=900, done=1); s.r('hc_int', x.ch, done=1, iso_inc=1, ch_halt=0); s.xn(us(125 * 4))
elif CASE == 'isonyet':                              # third NYET: the slot is used up, iso_inc, no new start-split
    s.emit('P', addr('hsts'), 1 << 16, 7 << 16, 900); s.chk('HS2-ISO'); x = Split(3, ISO, 1, 64); x.ss()
    for k in range(3): x.cs(k == 0); s.hs(NYET)
    s.poll('hc_int', 3, tries=900, done=1); s.r('hc_int', 3, done=1, iso_inc=1, ch_halt=0); s.xn(us(125 * 4))
print(s.save('ops/host_split2_%s_s%d.ops' % (CASE, seed)))
