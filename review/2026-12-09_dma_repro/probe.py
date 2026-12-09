"""BUG-054 related probes. argv: case ctrl|bug [ts16]. Run with cwd = this folder."""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'verification', 'tests', 'usb20'))
from usb2lib import *
from devlib import *
import hostlib

case, var = sys.argv[1], sys.argv[2]
s = Scn('probe_%s_%s' % (case, var), seed=1)
MPS = 64
s.emit('WD', 20000)
if case in ('hol', 'ep0', 'pend'):
    d, _ = dev_bringup(s, address=5)
    big = s.rnd(1024 if var == 'bug' else 192)
    arm_in(s, 1, big, MPS, 0x10000, wait=900, set_d0=1)           # the host does not read endpoint 1 yet
    d.tog_in[1] = 0
    other = s.rnd(MPS)
    if case == 'hol':
        s.chk('DBU-VER')
        arm_in(s, 2, other, MPS, 0x20000, wait=900, set_d0=1)
        d.tog_in[2] = 0
        d.in_(2, other)
    elif case == 'ep0':
        arm_in(s, 0, other, MPS, 0x20000, wait=900, set_d0=1)
        d.tog_in[0] = 0
        d.in_(0, other)
    else:
        old = s.rnd(MPS)
        arm_in(s, 2, old, MPS, 0x20000, wait=900, set_d0=1)       # job pending behind endpoint 1
        s.w('epi_ctl', 2, mps=MPS, type=BULK, ep_dis=1)           # software withdraws it
        s.poll('epi_ctl', 2, tries=400, active=0)
        s.w('fifo_ctl', tx_sel=2)
        s.w('fifo_ctl', tx_sel=2, fl_tx=1)
        s.poll('fifo_ctl', fl_tx=0)
        for k in range(len(big) // MPS):                          # the host now reads endpoint 1 completely
            d.in_(1, big[k * MPS:(k + 1) * MPS])
            s.idle_bus(200)
        new = s.rnd(MPS)
        arm_in(s, 2, new, MPS, 0x30000, wait=900, set_d0=1)
        d.tog_in[2] = 0
        d.in_(2, new)                                             # must be the new data
else:
    hostlib.host_bringup(s)
    p = hostlib.DevPartner(s, 9)
    if case == 'chdis':                                            # ctrl: STALL halts; bug: software disables the channel
        a = s.rnd(MPS)
        s.mw(0x20000, a)
        hostlib.hc_program(s, 0, 9, 1, 0, BULK, MPS, MPS, 1, 0x20000, pid=0)
        p.out(1, DATA0, a, answer=STALL if var == 'ctrl' else NAK)
        if var == 'bug':
            s.w('hc_ctrl', 0, mps=MPS, ep_num=1, ep_dir=0, ep_type=BULK, speed=0, dev_addr=9, ch_dis=1)
        s.poll('hc_int', 0, tries=400, ch_halt=1)
    elif case == 'hhol':
        big = s.rnd(4096 if var == 'bug' else 192)
        s.mw(0x10000, big)
        # interrupt OUT with a long polling interval: legal, the device simply is polled rarely
        hostlib.hc_program(s, 0, 9, 1, 0, INTR, MPS, len(big), len(big) // MPS, 0x10000, pid=0, poll_en=1, poll_rep=1, interval=0x400)
        p.out(1, DATA0, big[:MPS])
        s.idle_bus(900)
        other = s.rnd(MPS)
        s.mw(0x20000, other)
        hostlib.hc_program(s, 1, 9, 2, 0, BULK, MPS, MPS, 1, 0x20000, pid=0)
        p.out(2, DATA0, other)                                    # bulk channel must not wait for the slow one
    else:                                                          # horder
        a = s.rnd(MPS)
        s.mw(0x20000, a)
        if var in ('bug', 'shared'):
            hostlib.hc_program(s, 1, 9, 2, 0, BULK, MPS, MPS, 1, 0x20000, pid=0)
            p.out(2, DATA0, a, answer=NAK)                        # channel 1 stays active, its data is queued
        b = s.rnd(MPS)
        s.mw(0x30000, b)
        hostlib.hc_program(s, 0, 9, 1, 0, BULK, MPS, MPS, 1, 0x30000, pid=0)
        if var == 'shared':                                       # fixed RTL, shared queues: the owner goes first
            p.out(2, DATA0, a)
        p.out(1, DATA0, b)                                        # endpoint 1 must get the data of channel 0
print(s.save('ops/%s_%s.ops' % (case, var)))
