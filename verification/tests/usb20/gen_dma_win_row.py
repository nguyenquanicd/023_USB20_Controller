"""t_dma_win_row: the DMA window is checked against the AXI address range of whole beats.

Test ID and title: t_dma_win_row - window limit that is not aligned to the AXI beat (TEST-050)
Priority and rationale: P2. Before BUG-068 the window was checked with the byte length of a packet while the burst covers whole
  beats: a read fetched up to 3 bytes (7 on 64-bit AXI) above u2_dma_wlim, a write addressed them with WSTRB = 0.
Purpose: show that a packet whose last beat crosses u2_dma_wlim is refused before any AXI access on the receive and on the transmit
  side, and that the same packet is accepted when the last beat ends at wlim.
Requirements and features: REQ-IF-014, ERR-017; DEC-058; features axi_master_dma, dma_window.
DUT configuration and preconditions: builds dev_utmi8_axim (32-bit AXI, 4-byte beats) and dev_utmi16_axim (argument w16;
  64-bit AXI, 8-byte beats: the same addresses also cross or end on a beat).
Software flow:
  1. Bring-up of devlib with address 5; dma_wbase 0x6000; hsts.win_en = 1.
  2. Receive: wlim 0x603D (62 bytes from 0x6000); a 62-byte OUT packet into 0x6000 (16 beats end at 0x603F): refused. Then wlim
     0x603F: the same packet is stored.
  3. Transmit: wlim 0x610C; an IN transfer of 13 bytes from 0x6100 (4 beats end at 0x610F): refused. Then wlim 0x610F: sent.
Stimulus: register writes, OUT and IN transactions of the partner; random payloads.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  DWR-RXREJ | REQ-IF-014, ERR-017 | 62-byte OUT packet, wlim = buffer + 61 | dma_err; no AXI burst beyond 0x603D; buffer untouched | TB WIN a_axim_win, P, MC | 2000 bus cycles | a write burst that reaches 0x603F
  DWR-RXOK | REQ-IF-014 | the same packet with wlim = buffer + 63 | data stored; no dma_err | TB MC, R | 2000 bus cycles | a fitting packet refused
  DWR-TXREJ | REQ-IF-014, ERR-017 | IN transfer of 13 bytes, wlim = buffer + 12 | dma_err; no read beyond 0x610C | TB WIN a_axim_win, P | 400 polls | a read burst that reaches 0x610F
  DWR-TXOK | REQ-IF-014 | the same transfer with wlim = buffer + 15 | the partner reads the 13 bytes; done; no dma_err | TB XD, P, R | 400 polls | a fitting transfer refused
Expected outcome: no AXI burst leaves the window; a packet is refused exactly when its last beat crosses wlim.
Defect/fault targeted: BUG-068 (window end computed in bytes, burst issued in beats).
Checker/oracle: harness window monitor (op WIN, a_axim_win) and memory model; the register reads of this script.
Reproducibility: python env/scripts/regress.py full t_dma_win_row (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_dma_win_row in sim/index.csv; BUG-068 of docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys

from usb2lib import *
from devlib import *

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
s = Scn('dma_win_row', seed=seed)
DMA_ERR = 1 << 16
RXB, TXB = 0x6000, 0x6100


def clear():
    s.wraw('irq_raw', 0, IRQ_ALL)
    s.r('irq_raw', dma_err=0)


s.emit('WD', 20000)
d, _ = dev_bringup(s, address=5)
s.w('dma_wbase', addr=0x6000)
s.w('hsts', win_en=1)
clear()

# ---- receive: 62 bytes = 16 beats of 4 bytes, the last beat ends at 0x603F
s.chk('DWR-RXREJ')
s.w('dma_wlim', addr=RXB + 61)
s.idle_bus(100)
s.emit('WIN', RXB, RXB + 61)
s.mw(RXB, [0xEE] * 64)
arm_out(s, 1, 62, 1, 64, RXB, set_d0=1)
d.tog_out[1] = 0
d.out(1, s.rnd(62))
s.poll('irq_raw', tries=400, dma_err=1)
s.idle_bus(1000)
s.mc(RXB, [0xEE] * 64)
clear()
s.w1c('epo_int', 1, done=1)

s.chk('DWR-RXOK')
s.w('dma_wlim', addr=RXB + 63)
s.idle_bus(100)
s.emit('WIN', RXB, RXB + 63)
p = s.rnd(62)
arm_out(s, 1, 62, 1, 64, RXB, set_d0=1)
d.tog_out[1] = 0
d.out(1, p)
s.poll('sts', tries=400, rx_idle=1)
s.idle_bus(1000)
s.mc(RXB, p)
s.r('irq_raw', dma_err=0)

# ---- transmit: 13 bytes = 4 beats, the last beat ends at 0x610F
s.chk('DWR-TXREJ')
s.w('dma_wlim', addr=TXB + 12)
s.idle_bus(100)
s.emit('WIN', TXB, TXB + 12)
p = s.rnd(13)
s.mw(TXB, p + [0x55] * 3)
s.w('epi_dma', 1, addr=TXB)
s.w('epi_xfr', 1, xsize=13, pkt_cnt=1)
s.w('epi_ctl', 1, mps=64, type=BULK, ep_en=1, set_d0=1)
s.poll('irq_raw', tries=400, dma_err=1)
s.poll('sts', tries=400, tx_idle=1)
clear()
s.w('epi_ctl', 1, mps=64, type=BULK, ep_dis=1)
s.idle_bus(600)
s.w1c('epi_int', 1, done=1, ep_dis=1)

s.chk('DWR-TXOK')
s.w('dma_wlim', addr=TXB + 15)
s.idle_bus(100)
s.emit('WIN', TXB, TXB + 15)
s.w('epi_dma', 2, addr=TXB)
s.w('epi_xfr', 2, xsize=13, pkt_cnt=1)
s.w('epi_ctl', 2, mps=64, type=BULK, ep_en=1, set_d0=1)
d.tog_in[2] = 0
s.idle_bus(3000)
d.in_(2, p)
s.poll('epi_int', 2, tries=400, done=1)
s.r('irq_raw', dma_err=0)
tag = '_w16' if W == 16 else ''
print(s.save('ops/dma_win_row%s_s%d.ops' % (tag, seed)))
