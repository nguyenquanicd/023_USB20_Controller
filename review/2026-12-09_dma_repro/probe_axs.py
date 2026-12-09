"""AXI slave windows: is the transmit request back after software flushes a filled region? argv: ctrl|bug"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'verification', 'tests', 'usb20'))
from devlib import *

var = sys.argv[1]
s = Scn('probe_axsfl_%s' % var, seed=1)
d, _ = dev_bringup(s, address=5, ep_regions=((0, 16), (1, 64), (2, 64), (3, 16), (4, 64)))
s.w('hsts', win_en=1)
s.w('dma_cfg', burst_len=16, req_thr=32)
s.w('dma_map', 0, region=1, dir_in=1, ch_en=1)
s.w('epi_xfr', 1, xsize=4 * 64, pkt_cnt=4)
s.w('epi_ctl', 1, mps=64, type=BULK, ep_en=1, set_d0=1)
s.idle_bus(200)
s.emit('DR', 0, 1, 2000)                                   # empty region: request
if var == 'bug':
    for k in range(4):                                     # fill the region of 64 rows
        s.emit('AW', 1, 0x0000, 16, 0, *[0x11111111 * (k + 1)] * 16)
        s.idle_bus(100)
    s.emit('DR', 0, 0, 100)
s.w('epi_ctl', 1, mps=64, type=BULK, ep_dis=1)
s.poll('epi_ctl', 1, tries=400, active=0)
s.w('fifo_ctl', tx_sel=1)
s.w('fifo_ctl', tx_sel=1, fl_tx=1)
s.poll('fifo_ctl', fl_tx=0)
s.idle_bus(1000)
s.emit('DR', 0, 1, 2000)                                   # the region is empty again: request
print(s.save('ops/axsfl_%s.ops' % var))
