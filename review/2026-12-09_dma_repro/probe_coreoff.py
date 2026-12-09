"""Core disable and enable with transmit data still queued (BUG-062). argv: ctrl (with swrst) | bug (core_en only)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'verification', 'tests', 'usb20'))
from usb2lib import *
from devlib import *

var = sys.argv[1]
s = Scn('probe_coreoff_%s' % var, seed=1)
MPS = 64
s.emit('WD', 20000)
d, _ = dev_bringup(s, address=5)
arm_in(s, 1, s.rnd(1024), MPS, 0x10000, wait=900, set_d0=1)      # four packets stay queued
s.emit('SG', 0, 0)
s.linestate(1)
s.w('dctrl', dev_addr=0, soft_conn=0)
s.idle_bus(600)
s.w('ctrl', core_en=0, dma_en=1, ahb_err_stop=1)
s.idle_bus(600)
if var == 'ctrl':
    s.w('ctrl', swrst=1, ahb_err_stop=1)
    s.poll('ctrl', tries=400, swrst=0)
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
new = s.rnd(MPS)
arm_in(s, 1, new, MPS, 0x30000, wait=900, set_d0=1)
d.tog_in[1] = 0
d.in_(1, new)                                                    # must be the new data
print(s.save('ops/coreoff_%s.ops' % var))
