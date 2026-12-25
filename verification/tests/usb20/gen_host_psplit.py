"""t_host_psplit: split transactions through a hub that gives no answer to a periodic start-split.

Test ID and title: t_host_psplit - periodic start-split without a handshake, answers to the complete-split (TEST-060)
Priority and rationale: P1. Before BUG-078 the host waited for a handshake after a periodic start-split, repeated the start-split at once
  and halted an interrupt channel; no interrupt or isochronous transfer through a hub was possible (review PB-22, PB-26).
Purpose: show that an interrupt or isochronous start-split is sent once, that at most one complete-split follows per microframe, that an
  isochronous OUT has no complete-split, and that NYET, NAK, ERR and a missing answer lead to the right next step.
Requirements and features: REQ-FUNC-017, REQ-FUNC-038, REQ-FUNC-039; USB 2.0 chapter 11; DEC-069; feature split.
DUT configuration and preconditions: build host_utmi8_axim_ts16 (SPLIT_EN 1); bring-up at high speed; hub address 2, port 3, full-speed
  device address 5; endpoint number = channel number. One case per run (int, iso, nak, none, err).
Software flow:
  1. Program hc_spl and one channel (interval 1 for the periodic types), enable it.
  2. The script plays the hub; poll and read hc_int, compare the memory for IN, clear hc_int.
Stimulus: int: interrupt OUT, then interrupt IN, complete-splits answered NYET, then ACK or data. iso: isochronous IN (NYET, then data),
  isochronous OUT. nak: interrupt IN, complete-split answered NAK, then a second poll with data. none: interrupt IN, complete-splits
  without an answer. err: interrupt IN, then bulk IN, each complete-split answered ERR.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  HPS-SS | REQ-FUNC-038 | periodic channel enabled | SPLIT with SC 0, token, data for OUT | TB XS, XT, XD | 30000 CLK-PHY | wrong fields or data
  HPS-CS | REQ-FUNC-038 | hub silent, then NYET | SPLIT with SC 1, one or two SOF after the start-split, one SOF after a complete-split | TB XS, XT, SOFD | 30000 CLK-PHY | start-split repeated or two splits in one microframe
  HPS-NOCS | REQ-FUNC-038 | isochronous OUT start-split sent | nothing for four microframes, done | TB XN, P, R | 4 microframes | a complete-split is sent
  HPS-NAK | REQ-FUNC-038 | complete-split answered NAK | the next poll begins with a start-split | TB XS, XT | 30000 CLK-PHY | a complete-split without a start-split
  HPS-NONE | REQ-FUNC-038, 039 | no answer to the complete-split | three complete-splits, one per microframe, then ch_halt and timeout | TB XS, SOFD, P, R, XN | 900 polls | unlimited retry or two in one microframe
  HPS-ERR3 | REQ-FUNC-017, 039 | complete-split of an IN answered ERR | a new start-split each time; after the third ERR ch_halt and xact_err, then nothing | TB XS, SOFD, P, R, XN | 900 polls | the complete-split repeated, or no limit
  HPS-DONE | REQ-FUNC-038 | data or ACK for the complete-split | done without an error flag; memory equal to the data for IN | TB P, R, MC | 900 polls | flag or data wrong
Expected outcome: every transfer ends as its last hub answer demands.
Defect/fault targeted: BUG-078.
Checker/oracle: token layout of USB 2.0 8.4.2.2 and the split rules of DEC-069 in this script; harness XS/XT/XD/SOFD/XN/P/R/MC.
Not checked: start and end bits of isochronous OUT (review PB-24), the host ACK after complete-split IN data (dropped by FLUSH, PB-32), an OUT
  complete-split answered NAK or ERR (PB-25), microframe Y6 (PB-23).
Reproducibility: python env/scripts/regress.py full t_host_psplit (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_host_psplit in sim/index.csv; BUG-078 of docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys
from hostlib import *

seed = int(sys.argv[1]); CASE = sys.argv[2]
HUB, PORT, DEV = 2, 3, 5
ALL = dict(done=1, ch_halt=1, timeout=1, nak=1, nyet=1, stall=1, ack=1, xact_err=1, babble=1, tog_err=1, frm_ovr=1, poll_miss=1, iso_inc=1)
s = Scn('host_psplit_' + CASE, seed=seed)
s.emit('WD', 900000)
host_bringup(s)
s.wait(max(3000, us(500)))


class Split:
    """One split channel seen from the hub."""
    def __init__(x, ch, typ, dirin, n, pos=0):
        x.ch, x.dirin, x.n, x.et = ch, dirin, n, {ISO: 1, BULK: 2, INTR: 3}[typ]
        x.a = 0x1000 + 0x100 * ch; x.d = s.rnd(n); x.ep = ch
        s.mw(x.a, [0] * n if dirin else x.d)
        s.w('hc_spl', ch, hub_addr=HUB, port_addr=PORT, xact_pos=pos, comp_split=0, split_en=1)
        per = {} if typ == BULK else dict(poll_en=1, poll_rep=0, interval=1)
        hc_program(s, ch, DEV, x.ep, dirin, typ, n, n, 1, x.a, pid=0, speed=1, **per)
    def tok(x, sc):
        s.xs(HUB, sc, PORT, 0, 0, x.et, TMO); s.xt(IN if x.dirin else OUT, DEV, x.ep, 3000)
    def ss(x):
        x.tok(0)
        if not x.dirin: s.xd(DATA0, x.d, tmo=3000)
        if x.et == 2: s.wait(8); s.hs(ACK)
        s.emit('SOFM')
    def cs(x, first=False):
        x.tok(1); s.emit('SOFD', 1, 2 if first else 1); s.emit('SOFM'); s.wait(8)
    def good(x):
        if x.dirin: s.data(DATA0, x.d)
        elif x.et != 1: s.hs(ACK)
        s.chk('HPS-DONE')
        s.poll('hc_int', x.ch, tries=900, done=1)
        s.r('hc_int', x.ch, done=1, ch_halt=0, timeout=0, xact_err=0, iso_inc=0)
        if x.dirin: s.idle_bus(600); s.mc(x.a, x.d)
        if x.dirin and x.et != 1: s.emit('FLUSH')     # drops the ACK that the host still sends after the data (open, review PB-32)
        s.w1c('hc_int', x.ch, **ALL)
    def halt(x, to):
        s.poll('hc_int', x.ch, tries=900, ch_halt=1)
        s.r('hc_int', x.ch, done=0, ch_halt=1, timeout=to, xact_err=1 - to)
        s.xn(us(125 * 4)); s.w1c('hc_int', x.ch, **ALL)


def normal(ch, typ, dirin, n):
    x = Split(ch, typ, dirin, n); s.chk('HPS-SS'); x.ss(); s.chk('HPS-CS'); x.cs(True); s.hs(NYET); x.cs(); x.good()


if CASE == 'int':
    normal(3, INTR, 0, 8); normal(4, INTR, 1, 8)
elif CASE == 'iso':
    normal(3, ISO, 1, 64)
    x = Split(4, ISO, 0, 64, pos=3); s.chk('HPS-SS'); x.ss(); s.chk('HPS-NOCS'); s.xn(us(125 * 4)); x.good()
elif CASE == 'nak':
    x = Split(3, INTR, 1, 8); s.chk('HPS-SS'); x.ss(); x.cs(True); s.hs(NAK)
    s.chk('HPS-NAK'); x.ss(); x.cs(True); x.good()
elif CASE == 'none':
    x = Split(3, INTR, 1, 8); s.chk('HPS-SS'); x.ss(); s.chk('HPS-NONE')
    for k in range(3): x.cs(k == 0)
    x.halt(1)
elif CASE == 'err':
    for ch, typ, n in ((3, INTR, 8), (4, BULK, 64)):
        x = Split(ch, typ, 1, n); s.chk('HPS-ERR3')
        for k in range(3): x.ss(); x.cs(True); s.hs(ERR)
        x.halt(0)
print(s.save('ops/host_psplit_%s_s%d.ops' % (CASE, seed)))
