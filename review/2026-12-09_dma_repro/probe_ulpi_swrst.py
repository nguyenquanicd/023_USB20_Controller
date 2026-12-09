"""Soft reset while the ULPI link is in the middle of a bus transaction (ULPI builds), then recovery.

argv: <case> <gap>. case: fc = after the write core_en = 0 (the link writes Function Control); tx = while the device sends an IN
data packet; acc = during a PHY register read through u2_phy_acc; lp = while the PHY is in low power (device suspended). gap = CLK-BUS cycles before swrst is written. After the reset
the device is brought up again and sends one IN packet. Failures: assertion a_phy_row (PHY register holds 00h) or a time-out."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'verification', 'tests', 'usb20'))
from usb2lib import *
from devlib import *

case, gap = sys.argv[1], int(sys.argv[2])
s = Scn('probe_ulpi_swrst_%s_%d' % (case, gap), seed=1)
MPS = 64
s.emit('WD', 20000)
d, _ = dev_bringup(s, address=5)


def send(addr):
    data = s.rnd(MPS)
    arm_in(s, 1, data, MPS, addr, wait=900, set_d0=1)
    d.tog_in[1] = 0
    d.in_(1, data)
    s.poll('epi_int', 1, done=1)
    s.w('epi_int', 1, done=1)
    s.idle_bus(200)


send(0x10000)
if case == 'tx':                      # arm while the SOFs still run: without SOFs the device leaves high speed
    arm_in(s, 1, s.rnd(MPS), MPS, 0x20000, wait=900, set_d0=1)
s.emit('SG', 0, 0)
if case == 'lp':                      # idle with J: the device suspends and the link puts the PHY into low power
    s.linestate(1)
    s.poll('irq_raw', tries=4000, suspend=1)
    s.idle_bus(1500)
s.idle_bus(100 if case == 'tx' else 600)


def wait():
    if gap:
        s.idle_bus(gap)


if case == 'fc':
    s.w('ctrl', core_en=0, dma_en=1, ahb_err_stop=1)
    wait()
elif case == 'tx':
    s.token(IN, 5, 1)
    wait()
elif case == 'acc':
    s.w('phy_acc', reg_addr=0x04, rd_wr=0, start=1)
    wait()
s.w('ctrl', core_en=0, dma_en=1, ahb_err_stop=1, swrst=1)
s.poll('ctrl', tries=400, swrst=0)
s.idle_bus(1000)
s.emit('FLUSH')
if case == 'acc':
    s.poll('phy_acc', tries=400, start=0, busy=0)
s.linestate(1)
s.w('dctrl', dev_addr=0, soft_conn=0)
s.idle_bus(600)
s.w('ctrl', core_en=1, dma_en=1, ahb_err_stop=1)
s.wp(0, mode(1, 0, 1), MODE_MASK, 2000)
s.w('dctrl', dev_addr=0, soft_conn=1)
s.idle_bus(400)
dev_bus_reset(s)
s.emit('FLUSH')
s.emit('SG', 1, 300)
s.w('dctrl', dev_addr=5, soft_conn=1)
s.idle_bus(400)
d.addr = 5
send(0x30000)
print(s.save('ops/ulpirst_%s_g%d.ops' % (case, gap)))
