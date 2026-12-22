"""t_dma_desc_rerr: a descriptor read that ends with an AXI error response is not used.

Test ID and title: t_dma_desc_rerr - AXI read error on a scatter-gather descriptor fetch (TEST-053)
Priority and rationale: P1. Before BUG-071 the DMA decoded the beats of a descriptor read answered SLVERR or DECERR as a valid
  descriptor: the transmit fill read the buffer it named and sent it on USB, the receive drain wrote the packet to it and wrote a
  done status back; in both cases the list pointer advanced. AXI data of a beat with an error response is not valid.
Purpose: show that a descriptor fetch with an error response stops the transfer (section 10.1.8 DESC_RD -> ERR, ERR-012): axi_err
  and dma_err, no buffer access, no write-back, the list pointer unchanged; and that the same list is used normally after the DMA is
  restarted.
Requirements and features: REQ-IF-006 (RRESP errors reported), ERR-007, ERR-012; section 10.1.8; DEC-062; features axi_master_dma,
  sg_dma.
DUT configuration and preconditions: builds dev_utmi8_axim (32-bit AXI: a descriptor is a 2-beat burst) and dev_utmi16_axim
  (argument w16; 64-bit AXI: one beat). ahb_err_stop = 1 (devlib bring-up), so an AXI error halts the DMA until software restarts it.
Software flow:
  1. Bring-up of devlib with address 5; hsts.sg_mode = 1.
  2. IN endpoint 1, list 0x5000 (buffer 0x5800, 64 bytes); the harness answers the next read burst (the descriptor fetch) DECERR.
  3. axi_err = 1 and dma_err = 1; epi_dma still 0x5000; an IN token is answered NAK (the buffer was not read).
  4. Software clears the flags, restarts the DMA, retires and re-arms the endpoint on the same list: the packet is sent; epi_dma 0x5008.
  5. OUT endpoint 1, list 0x5100 (buffer 0x5900); the next read burst answers SLVERR; an OUT packet of 32 bytes is ACKed.
  6. axi_err = 1 and dma_err = 1; the buffer at 0x5900 and the descriptor are unchanged; epo_dma still 0x5100.
  7. Software restarts the DMA; the next OUT packet lands at 0x5900 and the descriptor is written back (short, 32 bytes not sent).
Stimulus: register writes, op AXE (error response of the next read burst), IN and OUT transactions of the partner; random payloads.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  DRE-TX | ERR-012, section 10.1.8 | DECERR on the transmit descriptor fetch | irq_raw.axi_err = 1, dma_err = 1 | TB P | 400 polls | a flag missing
  DRE-TXNOUSE | ERR-012 | the same | epi_dma = 0x5000; IN answered NAK | TB R, XH | one read | the pointer moved or the buffer was sent
  DRE-TXREC | ERR-007 | DMA restarted, endpoint armed again on the same list | 64 bytes of DATA0 equal to the buffer; done; epi_dma = 0x5008 | TB XD, P, R | 400 polls | NAK or wrong data
  DRE-RX | ERR-012, section 10.1.8 | SLVERR on the receive descriptor fetch | axi_err = 1, dma_err = 1; memory at 0x5900 and the descriptor unchanged; epo_dma = 0x5100 | TB P, MC, R | 400 polls | a write to the buffer, a write-back or a moved pointer
  DRE-RXREC | ERR-007 | DMA restarted, next OUT packet | packet at 0x5900; write-back done + short + notx 32; epo_dma = 0x5108 | TB P, MC, R | 400 polls | packet lost or misplaced
Expected outcome: an errored descriptor is never used; the list works after the restart.
Defect/fault targeted: BUG-071 (m_usb2_dma ignored RRESP of the descriptor beats).
Checker/oracle: register reads and memory compares of this script; the AXI checker of the harness.
Reproducibility: python env/scripts/regress.py full t_dma_desc_rerr (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_dma_desc_rerr in sim/index.csv; BUG-071 of docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys

from usb2lib import *
from devlib import *

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
s = Scn('dma_desc_rerr', seed=seed)
MPS = 64
DECERR, SLVERR = 3, 2


def le32(v):
    return [(v >> (8 * i)) & 0xFF for i in range(4)]


def desc(buf, length, sw=0):
    return le32(buf) + le32(length | (sw << 16))


def wb(notx, err, sw=0):
    """Second word of a written-back descriptor: notx, sw, done, err, short."""
    return le32(notx | (sw << 16) | (1 << 24) | (err << 25) | ((1 if (notx and not err) else 0) << 26))


def clear():
    s.wraw('irq_raw', 0, IRQ_ALL)
    s.idle_bus(40)
    s.r('irq_raw', axi_err=0, dma_err=0)


def restart_dma():
    s.w('ctrl', core_en=1, dma_en=0, ahb_err_stop=1)
    s.idle_bus(40)
    s.w('ctrl', core_en=1, dma_en=1, ahb_err_stop=1)
    s.idle_bus(40)


s.emit('WD', 40000)
d, _ = dev_bringup(s, address=5)
s.w('hsts', sg_mode=1)
s.idle_bus(200)
clear()

# ---- steps 2 and 3: DECERR on the transmit descriptor fetch
s.chk('DRE-TX')
p = s.rnd(MPS)
s.mw(0x5800, p)
s.mw(0x5000, desc(0x5800, MPS, 1))
s.emit('AXE', 1, 0, DECERR)                                # next read burst: the descriptor fetch
s.w('epi_dma', 1, addr=0x5000)
s.w('epi_xfr', 1, xsize=MPS, pkt_cnt=1)
s.w('epi_ctl', 1, mps=MPS, type=BULK, ep_en=1, set_d0=1)
s.poll('irq_raw', tries=400, axi_err=1)
s.idle_bus(3000)
s.r('irq_raw', axi_err=1, dma_err=1)
s.chk('DRE-TXNOUSE')
s.r('epi_dma', 1, addr=0x5000)
d.tog_in[1] = 0
d.in_(1, expect=NAK)

# ---- step 4: restart, re-arm on the same list
s.chk('DRE-TXREC')
clear()
restart_dma()
s.w('epi_ctl', 1, mps=MPS, type=BULK, ep_dis=1)
s.idle_bus(600)
s.wraw('epi_int', 1, 0xFFFFFFFF)
s.w('epi_dma', 1, addr=0x5000)
s.w('epi_xfr', 1, xsize=MPS, pkt_cnt=1)
s.w('epi_ctl', 1, mps=MPS, type=BULK, ep_en=1, set_d0=1)
s.idle_bus(3000)
d.tog_in[1] = 0
d.in_(1, p)
s.poll('epi_int', 1, tries=400, done=1)
s.r('epi_dma', 1, addr=0x5008)
s.r('irq_raw', axi_err=0, dma_err=0)

# ---- steps 5 and 6: SLVERR on the receive descriptor fetch
s.chk('DRE-RX')
s.mw(0x5900, [0xEE] * MPS)
d0 = desc(0x5900, MPS, 2)
s.mw(0x5100, d0)
s.w('epo_dma', 1, addr=0x5100)
s.w('epo_xfr', 1, xsize=MPS * 2, pkt_cnt=2)
s.w('epo_ctl', 1, mps=MPS, type=BULK, ep_en=1, set_d0=1)
s.idle_bus(600)
s.emit('AXE', 1, 0, SLVERR)                                # next read burst: the descriptor fetch of the packet
d.tog_out[1] = 0
d.out(1, s.rnd(32))
s.poll('irq_raw', tries=400, axi_err=1)
s.idle_bus(2000)
s.r('irq_raw', axi_err=1, dma_err=1)
s.mc(0x5900, [0xEE] * MPS)
s.mc(0x5100, d0)
s.r('epo_dma', 1, addr=0x5100)

# ---- step 7: restart; the next packet uses the same descriptor
s.chk('DRE-RXREC')
clear()
restart_dma()
p = s.rnd(32)
d.out(1, p)
s.poll('sts', tries=400, rx_idle=1)
s.idle_bus(1500)
s.mc(0x5900, p)
s.mc(0x5104, wb(MPS - 32, 0, 2))
s.r('epo_dma', 1, addr=0x5108)
s.r('irq_raw', axi_err=0, dma_err=0)
tag = '_w16' if W == 16 else ''
print(s.save('ops/dma_desc_rerr%s_s%d.ops' % (tag, seed)))
