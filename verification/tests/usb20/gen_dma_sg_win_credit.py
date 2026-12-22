"""t_dma_sg_win_credit: a scatter-gather window violation does not cost queue credit; the endpoint can be armed again.

Test ID and title: t_dma_sg_win_credit - credit after a window violation of a scatter-gather transmit buffer (TEST-051)
Priority and rationale: P1. Before BUG-069 the DMA charged the rows of a packet it never read to the queue credit when a
  scatter-gather transmit descriptor pointed outside the window: an IN endpoint whose region holds one packet then never sent again
  (the host got NAK) until ep_dis, core_en or a soft reset.
Purpose: show that the violation is reported (dma_err, descriptor written back with err) and that two valid lists armed next on the
  same endpoint, without ep_dis, are both sent.
Requirements and features: REQ-IF-014, ERR-017; DEC-060; section 9 descriptor write-back; features axi_master_dma, sg_dma,
  dma_window.
DUT configuration and preconditions: builds dev_utmi8_axim (32-bit AXI, 4-byte rows) and dev_utmi16_axim (argument w16; 64-bit
  AXI, 8-byte rows). The region of IN endpoint 2 holds exactly one 64-byte packet (16 words, the minimum of u2_epi_buf.size;
  16 or 8 rows), so one lost packet of credit stops the endpoint.
Software flow:
  1. Bring-up of devlib with address 5 and the one-packet region of endpoint 2; the harness window monitor (op WIN) allows AXI
     bursts only in 0x0000 to 0x8FFF; dma_wbase 0x6000, dma_wlim 0x8FFF, hsts.win_en = 1, hsts.sg_mode = 1.
  2. List L1 at 0x8000: one descriptor of 64 bytes whose buffer 0xF000 is outside the window; arm IN endpoint 2.
  3. dma_err = 1, tx_idle = 1, epi_dma = L1 + 8, the descriptor written back with done and err and 64 bytes not sent.
  4. Without ep_dis: list L2 at 0x8040 with a valid buffer; arm; the partner reads 64 bytes; done; descriptor written back done.
  5. Without ep_dis: list L3 at 0x8080 with a second valid buffer; arm; the partner reads 64 bytes; done.
Stimulus: register writes, IN tokens of the partner; random payloads.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  SWC-BAD | REQ-IF-014, ERR-017 | IN endpoint 2 armed with a descriptor buffer outside the window | irq_raw.dma_err = 1; tx_idle = 1; no AXI burst at 0xF000 | TB P, a_axim, a_axim_win | 400 polls | no dma_err, or a burst outside the window
  SWC-WB | REQ-IF-014, section 9 | the violated descriptor | epi_dma = L1 + 8; write-back word: done, err, notx 64 | TB R, MC | one read | pointer not moved or err missing
  SWC-REARM | ERR-017, DEC-060 | list L2 armed without ep_dis | the 64 buffer bytes are sent in DATA0; done; no new dma_err | TB XD, P, R | 400 polls | NAK (credit lost) or wrong data
  SWC-REARM-WB | section 9 | the descriptor of L2 | epi_dma = L2 + 8; write-back word: done, notx 0 | TB R, MC | one read | pointer or write-back wrong
  SWC-AGAIN | DEC-060 | list L3 armed without ep_dis | the 64 buffer bytes are sent in DATA1; done | TB XD, P | 400 polls | NAK or wrong data (credit not fully back)
Expected outcome: the violation is reported and costs nothing; the endpoint keeps working.
Defect/fault targeted: BUG-069 (m_usb2_dma kept reg_t_rows after w_t_win_hit and T_UPD subtracted it from the credit).
Checker/oracle: the AXI checker and the window monitor of the harness, the register reads and memory compares of this script.
Reproducibility: python env/scripts/regress.py full t_dma_sg_win_credit (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_dma_sg_win_credit in sim/index.csv; BUG-069 of docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys

from usb2lib import *
from devlib import *

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
s = Scn('dma_sg_win_credit', seed=seed)
MPS = 64
DMA_ERR = 1 << 16
WORDS = MPS // 4                                           # one packet in 32-bit words (unit of u2_epi_buf.size)
L1, L2, L3, BUF2, BUF3, BAD = 0x8000, 0x8040, 0x8080, 0x8100, 0x8200, 0xF000


def le32(v):
    return [(v >> (8 * i)) & 0xFF for i in range(4)]


def desc(buf, length, sw=0):
    return le32(buf) + le32(length | (sw << 16))


def wb(notx, err, sw=0):
    """Second word of a written-back transmit descriptor: notx, sw, done, err, short."""
    return le32(notx | (sw << 16) | (1 << 24) | (err << 25) | ((1 if (notx and not err) else 0) << 26))


def arm_list(lst, buf, length, sw):
    s.mw(lst, desc(buf, length, sw))
    s.w('epi_dma', 2, addr=lst)
    s.w('epi_xfr', 2, xsize=length, pkt_cnt=1)
    s.w('epi_ctl', 2, mps=MPS, type=BULK, ep_en=1)


s.emit('WD', 40000)
d, _ = dev_bringup(s, address=5, ep_regions=((0, 16), (1, 64), (2, WORDS), (3, 64), (4, 64)))
s.emit('WIN', 0x0, 0x8FFF)                                 # harness monitor: every AXI burst must lie in 0x0000 to 0x8FFF
s.w('dma_wbase', addr=0x6000)
s.w('dma_wlim', addr=0x8FFF)
s.w('hsts', win_en=1, sg_mode=1)
s.idle_bus(200)
s.wraw('irq_raw', 0, IRQ_ALL)

# ---- steps 2 and 3: descriptor buffer outside the window
s.chk('SWC-BAD')
s.mw(L1, desc(BAD, MPS, 1))
s.w('epi_dma', 2, addr=L1)
s.w('epi_xfr', 2, xsize=MPS, pkt_cnt=1)
s.w('epi_ctl', 2, mps=MPS, type=BULK, ep_en=1, set_d0=1)
s.poll('irq_raw', tries=400, dma_err=1)
s.poll('sts', tries=400, tx_idle=1)
s.chk('SWC-WB')
s.r('epi_dma', 2, addr=L1 + 8)
s.mc(L1 + 4, wb(MPS, 1, 1))
s.wraw('irq_raw', 0, DMA_ERR)
s.wraw('epi_int', 2, 0xFFFFFFFF)
s.idle_bus(600)

# ---- step 4: a valid list on the same endpoint, no ep_dis
s.chk('SWC-REARM')
p2 = s.rnd(MPS)
s.mw(BUF2, p2)
arm_list(L2, BUF2, MPS, 2)
s.idle_bus(3000)
d.tog_in[2] = 0
d.in_(2, p2)
s.poll('epi_int', 2, tries=400, done=1)
s.r('irq_raw', dma_err=0)
s.chk('SWC-REARM-WB')
s.r('epi_dma', 2, addr=L2 + 8)
s.mc(L2 + 4, wb(0, 0, 2))
s.wraw('epi_int', 2, 0xFFFFFFFF)
s.idle_bus(600)

# ---- step 5: a second valid list, no ep_dis
s.chk('SWC-AGAIN')
p3 = s.rnd(MPS)
s.mw(BUF3, p3)
arm_list(L3, BUF3, MPS, 3)
s.idle_bus(3000)
d.in_(2, p3)
s.poll('epi_int', 2, tries=400, done=1)
s.r('irq_raw', dma_err=0)
tag = '_w16' if W == 16 else ''
print(s.save('ops/dma_sg_win_credit%s_s%d.ops' % (tag, seed)))
