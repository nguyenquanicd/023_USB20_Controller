"""Soft reset after completed traffic, then traffic again (BUG-063). argv: ctrl (no swrst) | bug (swrst), optional n."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'verification', 'tests', 'usb20'))
from usb2lib import *
from devlib import *

var = sys.argv[1]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 2
s = Scn('probe_swrst_%s' % var, seed=1)
MPS = 64
s.emit('WD', 20000)
d, _ = dev_bringup(s, address=5)


def send(addr, set_d0=1):
    data = s.rnd(MPS)
    arm_in(s, 1, data, MPS, addr, wait=900, set_d0=set_d0)
    d.tog_in[1] = 0
    d.in_(1, data)
    s.poll('epi_int', 1, done=1)
    s.w('epi_int', 1, done=1)
    s.idle_bus(200)


for k in range(n):
    send(0x10000 + 0x100 * k)                                    # completed transfers: nothing stays queued
s.emit('SG', 0, 0)
s.linestate(1)
s.w('dctrl', dev_addr=0, soft_conn=0)
s.idle_bus(600)
s.w('ctrl', core_en=0, dma_en=1, ahb_err_stop=1)
s.idle_bus(600)
if var == 'bug':
    s.w('ctrl', swrst=1, ahb_err_stop=1)
    s.poll('ctrl', tries=400, swrst=0)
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
send(0x30000)                                                    # must be the new data
send(0x31000, set_d0=1)
print(s.save('ops/swrst_%s.ops' % var))
