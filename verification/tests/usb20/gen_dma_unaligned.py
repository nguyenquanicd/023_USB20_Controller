"""t_dma_unaligned: a misaligned DMA address is refused with dma_err and never reaches the AXI bus.

Test ID and title: t_dma_unaligned - misaligned buffer and descriptor addresses of the AXI master DMA (TEST-052)
Priority and rationale: P1. Before BUG-070 the DMA put any software or descriptor address on AxADDR: an unaligned buffer gave an
  unaligned AxADDR with full-width beats, and an unaligned buffer less than one beat below 4 KB gave AxLEN = 0xFF, a 256-beat burst
  across the 4 KB boundary.
Purpose: show that each kind of misaligned address (plain transmit and receive buffers, scatter-gather list pointer, transmit and
  receive descriptor buffers) is refused before any AXI access with dma_err, that descriptors are written back with err, and that
  the same endpoint then works with an aligned address.
Requirements and features: REQ-IF-006; section 9 (descriptors aligned to 8 bytes); CSR Limits of u2_epi_dma/u2_epo_dma (aligned to
  the AXI data width); ERR-020; DEC-061; features axi_master_dma, sg_dma.
DUT configuration and preconditions: builds dev_utmi8_axim (32-bit AXI, beats of 4 bytes) and dev_utmi16_axim (argument w16;
  64-bit AXI, beats of 8 bytes). Window off (hsts.win_en = 0): the check does not depend on it.
Software flow:
  1. Bring-up of devlib with address 5.
  2. IN endpoint 1, plain DMA, buffer half a beat below 0x2000 (0x1FFE or 0x1FFC); dma_err; ep_dis; arm again at 0x3000 and send.
  3. OUT endpoint 1, plain DMA, buffer 0x4001; the packet is dropped with dma_err and memory unchanged; arm again at 0x4100.
  4. sg_mode = 1. IN endpoint 2 with list pointer 0x5004 (not 8-aligned); dma_err, pointer unchanged; ep_dis; arm again at 0x5040.
  5. IN endpoint 3, list 0x5080 whose descriptor buffer is 0x5102; dma_err, descriptor written back with err; a list at 0x50C0 armed
     next without ep_dis is sent.
  6. OUT endpoint 2, list 0x5200: descriptor 0 buffer 0x5302 (misaligned), descriptor 1 buffer 0x5400; two OUT packets: the first
     is refused (written back with err, memory unchanged, dma_err), the second lands at 0x5400.
Stimulus: register writes, IN and OUT transactions of the partner; random payloads.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  UAL-TX4K | REQ-IF-006, ERR-020 | IN buffer half a beat below 4 KB | dma_err; tx_idle; no AXI burst (no AxLEN 0xFF, no unaligned AxADDR) | TB P, a_axim | 400 polls | dma_err missing or an AXI protocol error
  UAL-TXOK | REQ-IF-006 | the same endpoint armed at an aligned buffer | the packet carries the buffer; done | TB XD, P | 400 polls | NAK or wrong data
  UAL-RX | REQ-IF-006, ERR-020 | OUT buffer 0x4001 | dma_err; memory at 0x4000 unchanged; then an aligned buffer receives the next packet | TB P, MC, a_axim | 400 polls | an unaligned AWADDR, memory written, or the next packet lost
  UAL-SGPTR | section 9, ERR-020 | list pointer 0x5004 | dma_err; epi_dma unchanged; tx_idle; an aligned list is then sent | TB P, R, XD | 400 polls | a descriptor read at 0x5004 or no dma_err
  UAL-SGTX | section 9, ERR-020 | transmit descriptor buffer 0x5102 | dma_err; write-back done + err + notx 64; the next list is sent | TB P, MC, XD | 400 polls | a buffer read or no err
  UAL-SGRX | section 9, ERR-020 | receive descriptor buffer 0x5302 | write-back done + err; memory at 0x5300 unchanged; next packet at 0x5400, write-back short | TB P, MC | 400 polls | an unaligned AWADDR or wrong memory
Expected outcome: no AXI protocol error at all; every misaligned address is reported by dma_err; the endpoints keep working.
Defect/fault targeted: BUG-070 (m_usb2_dma had no alignment check of buffer and descriptor addresses).
Checker/oracle: the AXI checker of the harness (a_axim: alignment, burst length, 4 KB), register reads and memory compares.
Reproducibility: python env/scripts/regress.py full t_dma_unaligned (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_dma_unaligned in sim/index.csv; BUG-070 of docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys

from usb2lib import *
from devlib import *

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
s = Scn('dma_unaligned', seed=seed)
MPS = 64
BEAT = 4 if W == 8 else 8
DMA_ERR = 1 << 16


def le32(v):
    return [(v >> (8 * i)) & 0xFF for i in range(4)]


def desc(buf, length, sw=0):
    return le32(buf) + le32(length | (sw << 16))


def wb(notx, err, sw=0):
    """Second word of a written-back descriptor: notx, sw, done, err, short."""
    return le32(notx | (sw << 16) | (1 << 24) | (err << 25) | ((1 if (notx and not err) else 0) << 26))


def clear():
    s.wraw('irq_raw', 0, IRQ_ALL)
    s.r('irq_raw', dma_err=0)


s.emit('WD', 40000)
d, _ = dev_bringup(s, address=5)
clear()

# ---- step 2: plain IN buffer half a beat below 4 KB (AxLEN = 0xFF before the fix)
s.chk('UAL-TX4K')
bad = 0x2000 - BEAT // 2
s.mw(bad, s.rnd(MPS))
s.w('epi_dma', 1, addr=bad)
s.w('epi_xfr', 1, xsize=MPS, pkt_cnt=1)
s.w('epi_ctl', 1, mps=MPS, type=BULK, ep_en=1, set_d0=1)
s.poll('irq_raw', tries=400, dma_err=1)
s.poll('sts', tries=400, tx_idle=1)
clear()
s.w('epi_ctl', 1, mps=MPS, type=BULK, ep_dis=1)
s.idle_bus(600)
s.w1c('epi_int', 1, done=1, ep_dis=1)
s.chk('UAL-TXOK')
p = s.rnd(MPS)
arm_in(s, 1, p, MPS, 0x3000, set_d0=1)
d.tog_in[1] = 0
d.in_(1, p)
s.poll('epi_int', 1, tries=400, done=1)
s.r('irq_raw', dma_err=0)

# ---- step 3: plain OUT buffer 0x4001
s.chk('UAL-RX')
s.mw(0x4000, [0xEE] * MPS)
arm_out(s, 1, 32, 1, MPS, 0x4001, set_d0=1)
d.tog_out[1] = 0
d.out(1, s.rnd(32))
s.poll('irq_raw', tries=400, dma_err=1)
s.idle_bus(1000)
s.mc(0x4000, [0xEE] * MPS)
clear()
s.w1c('epo_int', 1, done=1)
p = s.rnd(32)
arm_out(s, 1, 32, 1, MPS, 0x4100, set_d0=1)
d.tog_out[1] = 0
d.out(1, p)
s.poll('sts', tries=400, rx_idle=1)
s.idle_bus(1000)
s.mc(0x4100, p)
s.r('irq_raw', dma_err=0)

# ---- step 4: scatter-gather list pointer not aligned to 8 bytes
s.w('hsts', sg_mode=1)
s.idle_bus(200)
s.chk('UAL-SGPTR')
p = s.rnd(MPS)
s.mw(0x5800, p)
s.mw(0x5004, desc(0x5800, MPS, 1))
s.w('epi_dma', 2, addr=0x5004)
s.w('epi_xfr', 2, xsize=MPS, pkt_cnt=1)
s.w('epi_ctl', 2, mps=MPS, type=BULK, ep_en=1, set_d0=1)
s.poll('irq_raw', tries=400, dma_err=1)
s.poll('sts', tries=400, tx_idle=1)
s.r('epi_dma', 2, addr=0x5004)
clear()
s.w('epi_ctl', 2, mps=MPS, type=BULK, ep_dis=1)
s.idle_bus(600)
s.w1c('epi_int', 2, done=1, ep_dis=1)
s.mw(0x5040, desc(0x5800, MPS, 2))
s.w('epi_dma', 2, addr=0x5040)
s.w('epi_xfr', 2, xsize=MPS, pkt_cnt=1)
s.w('epi_ctl', 2, mps=MPS, type=BULK, ep_en=1, set_d0=1)
s.idle_bus(3000)
d.tog_in[2] = 0
d.in_(2, p)
s.poll('epi_int', 2, tries=400, done=1)
s.r('irq_raw', dma_err=0)

# ---- step 5: transmit descriptor buffer misaligned
s.chk('UAL-SGTX')
s.mw(0x5080, desc(0x5102, MPS, 3))
s.w('epi_dma', 3, addr=0x5080)
s.w('epi_xfr', 3, xsize=MPS, pkt_cnt=1)
s.w('epi_ctl', 3, mps=MPS, type=BULK, ep_en=1, set_d0=1)
s.poll('irq_raw', tries=400, dma_err=1)
s.poll('sts', tries=400, tx_idle=1)
s.r('epi_dma', 3, addr=0x5088)
s.mc(0x5084, wb(MPS, 1, 3))
clear()
s.wraw('epi_int', 3, 0xFFFFFFFF)
s.idle_bus(600)
p = s.rnd(MPS)
s.mw(0x5900, p)
s.mw(0x50C0, desc(0x5900, MPS, 4))
s.w('epi_dma', 3, addr=0x50C0)
s.w('epi_xfr', 3, xsize=MPS, pkt_cnt=1)
s.w('epi_ctl', 3, mps=MPS, type=BULK, ep_en=1)
s.idle_bus(3000)
d.tog_in[3] = 0
d.in_(3, p)
s.poll('epi_int', 3, tries=400, done=1)
s.r('irq_raw', dma_err=0)

# ---- step 6: receive descriptor buffer misaligned, then an aligned one
s.chk('UAL-SGRX')
s.mw(0x5300, [0xEE] * MPS)
s.mw(0x5200, desc(0x5302, MPS, 5) + desc(0x5400, MPS, 6))
s.w('epo_dma', 2, addr=0x5200)
s.w('epo_xfr', 2, xsize=MPS * 2, pkt_cnt=2)
s.w('epo_ctl', 2, mps=MPS, type=BULK, ep_en=1, set_d0=1)
s.idle_bus(600)
d.tog_out[2] = 0
d.out(2, s.rnd(32))
s.poll('irq_raw', tries=400, dma_err=1)
s.idle_bus(1200)
s.mc(0x5300, [0xEE] * MPS)
s.mc(0x5204, wb(MPS, 1, 5))
clear()
p = s.rnd(32)
d.out(2, p)
s.poll('sts', tries=400, rx_idle=1)
s.idle_bus(1200)
s.mc(0x5400, p)
s.mc(0x520C, wb(MPS - 32, 0, 6))
s.r('epo_dma', 2, addr=0x5210)
s.r('irq_raw', dma_err=0)
tag = '_w16' if W == 16 else ''
print(s.save('ops/dma_unaligned%s_s%d.ops' % (tag, seed)))
