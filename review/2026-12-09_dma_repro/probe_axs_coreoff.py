"""AXI slave windows: core disable and enable with transmit data still queued (BUG-062). argv: ctrl|bug"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'verification', 'tests', 'usb20'))
from usb2lib import *
from devlib import *

var = sys.argv[1]
s = Scn('probe_axscoff_%s' % var, seed=1)
s.emit('WD', 20000)
d, _ = dev_bringup(s, address=5, ep_regions=((0, 16), (1, 64), (2, 64), (3, 16), (4, 64)))


def setup():
    s.w('hsts', win_en=1)
    s.w('dma_cfg', burst_len=16, req_thr=16)
    s.w('dma_map', 0, region=1, dir_in=1, ch_en=1)


def fill(words):
    for word in words:
        s.emit('AW', 1, 0x0000, 16, 0, *[word] * 16)
        s.idle_bus(100)


setup()
s.w('epi_xfr', 1, xsize=4 * 64, pkt_cnt=4)
s.w('epi_ctl', 1, mps=64, type=BULK, ep_en=1, set_d0=1)
s.idle_bus(200)
s.emit('DR', 0, 1, 2000)
if var == 'bug':
    fill([0x11111111, 0x22222222])                               # two packets stay queued
s.emit('SG', 0, 0)
s.linestate(1)
s.w('dctrl', dev_addr=0, soft_conn=0)
s.idle_bus(600)
s.w('ctrl', core_en=0, dma_en=1, ahb_err_stop=1)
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
s.w('epi_ctl', 1, mps=64, type=BULK, ep_dis=1)
s.poll('epi_ctl', 1, tries=400, active=0)
s.w('epi_int', 1, ep_dis=1)
s.w('epi_xfr', 1, xsize=64, pkt_cnt=1)
s.w('epi_ctl', 1, mps=64, type=BULK, ep_en=1, set_d0=1)
s.idle_bus(300)
s.emit('DR', 0, 1, 2000)
fill([0xA5A5A5A5])
s.idle_bus(600)
d.tog_in[1] = 0
d.in_(1, [0xA5] * 64)                                            # must be the new data
print(s.save('ops/axscoff_%s.ops' % var))
