"""t_host_chdis: software disable and halt of host channels.

Test ID and title: t_host_chdis - ch_dis raises ch_halt, the channel and its queue can be used again (TEST-042)
Priority and rationale: P1. Time-outs of the driver end a transfer with ch_dis; without ch_halt the driver hangs.
Purpose: ch_dis of a waiting, a polling and a running channel raises ch_halt; the queued data of the channel is discarded by
  hardware; the channel and the other channels of the class then send their own data.
Requirements and features: REQ-FUNC-045, REQ-FUNC-042, REQ-FUNC-046; features host_channels, dma; DEC-050, DEC-051.
DUT configuration and preconditions: host AXI-master build (host_utmi8_axim_ts16 or host_utmi8_axim_chq_ts16), argument ts16.
Software flow:
  1. Bulk OUT channel answered with NAK: ch_dis; program the same channel with new data.
  2. Bulk IN channel answered with NAK: ch_dis.
  3. Interrupt OUT channel with a long polling interval: ch_dis between two polls.
  4. ch_dis written while a transaction waits for its handshake.
  5. Long OUT transfer ended by STALL, then another channel of the same class, without a software flush.
Stimulus: handshakes of the partner (NAK, ACK, STALL); random payloads.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  HCD-NAK | REQ-FUNC-045 | ch_dis of a NAKed OUT channel | ch_halt = 1, ch_en = 0, ch_dis = 0 | TB P | 400 polls | no halt
  HCD-REARM | REQ-FUNC-042 | the same channel with new data | the new data on the bus, done | TB XD, P | 400 polls | data of the first transfer
  HCD-IN | REQ-FUNC-045 | ch_dis of a NAKed IN channel | ch_halt = 1 | TB P | 400 polls | no halt
  HCD-POLL | REQ-FUNC-045 | ch_dis of a polled interrupt channel between polls | ch_halt = 1; a new transfer sends new data | TB P, XD | 400 polls | no halt or old data
  HCD-BUSY | REQ-FUNC-045 | ch_dis during a transaction | no ch_halt before the handshake, ch_halt after it | TB R, P | 400 polls | early halt or none
  HCD-STALL | REQ-FUNC-046, REQ-FUNC-042 | long transfer halted by STALL, another channel armed | the other channel sends its own data | TB XD, P | 400 polls | data of the halted channel or nothing
Expected outcome: as the CSR description of ch_dis.
Defect/fault targeted: ch_halt not raised (BUG-061), data of a halted channel sent by another one (BUG-057).
Checker/oracle: payloads of this generator; harness operations.
Reproducibility: python env/scripts/regress.py full t_host_chdis (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_host_chdis in sim/index.csv; docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys

from usb2lib import *
import hostlib

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
s = Scn('host_chdis', seed=seed)
MPS = 64
s.emit('WD', 40000)
hostlib.host_bringup(s)
p = hostlib.DevPartner(s, 9)


def disable(ch, ep, typ, direction=0):
    s.w('hc_ctrl', ch, mps=MPS, ep_num=ep, ep_dir=direction, ep_type=typ, speed=0, dev_addr=9, ch_dis=1)


def halted(ch):
    s.poll('hc_int', ch, tries=400, ch_halt=1)
    s.poll('hc_ctrl', ch, tries=400, ch_en=0, ch_dis=0)
    s.wraw('hc_int', ch, 0x1FFF)


def out_xfer(ch, ep, n, addr, typ=BULK, **cfg):
    data = s.rnd(n * MPS)
    s.mw(addr, data)
    hostlib.hc_program(s, ch, 9, ep, 0, typ, MPS, len(data), n, addr, pid=0, **cfg)
    return data


def finish_out(ch, ep, data):
    for k in range(0, len(data), MPS):
        p.out(ep, DATA1 if (k // MPS) & 1 else DATA0, data[k:k + MPS])
    s.poll('hc_int', ch, tries=400, done=1)
    s.wraw('hc_int', ch, 0x1FFF)


old = out_xfer(0, 1, 2, 0x10000)
p.out(1, DATA0, old[:MPS], answer=NAK)
s.chk('HCD-NAK')
disable(0, 1, BULK)
halted(0)
s.idle_bus(600)
s.emit('FLUSH')                                           # a retry that was already on the bus when ch_dis was written
s.chk('HCD-REARM')
new = out_xfer(0, 1, 2, 0x11000)
finish_out(0, 1, new)

hostlib.hc_program(s, 1, 9, 2, 1, BULK, MPS, MPS, 1, 0x12000, pid=0)
p.in_hs(2, NAK)
s.chk('HCD-IN')
disable(1, 2, BULK, 1)
halted(1)
s.idle_bus(600)
s.emit('FLUSH')

old = out_xfer(2, 3, 2, 0x13000, typ=INTR, poll_en=1, poll_rep=1, interval=0x400)
p.out(3, DATA0, old[:MPS])
s.chk('HCD-POLL')
disable(2, 3, INTR)
halted(2)
new = out_xfer(2, 3, 1, 0x14000, typ=INTR)
finish_out(2, 3, new)

old = out_xfer(0, 1, 2, 0x15000)
s.chk('HCD-BUSY')
s.xt(OUT, 9, 1, hostlib.TMO)
s.xd(DATA0, old[:MPS], tmo=hostlib.TMO)
disable(0, 1, BULK)
s.r('hc_int', 0, ch_halt=0)
s.hs(ACK)
halted(0)
s.idle_bus(600)
s.emit('FLUSH')

old = out_xfer(0, 1, 16, 0x16000)
s.chk('HCD-STALL')
p.out(1, DATA0, old[:MPS], answer=STALL)
s.poll('hc_int', 0, tries=400, ch_halt=1, stall=1)
s.wraw('hc_int', 0, 0x1FFF)
new = out_xfer(1, 2, 2, 0x17000)
finish_out(1, 2, new)
s.poll('sts', tries=400, tx_idle=1)
print(s.save('ops/host_chdis_s%d.ops' % seed))
