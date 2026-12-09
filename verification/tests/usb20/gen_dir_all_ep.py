"""t_dir_all_ep: traffic, status flags and 32-bit DMA addresses on every endpoint and every host channel.

Test ID and title: t_dir_all_ep - one OUT and one IN transfer with error and status events on all 15 device endpoints or all 16 host channels
Priority and rationale: P1. Traffic tests use endpoints 0 to 4 and channels 0 to 7; a fault in the flags, toggles, DMA address or interrupt
  path of a higher instance, or in the upper DMA address bits, would pass every other test.
Purpose: show that each endpoint and channel moves data without change to and from a DMA address with its own upper 12 bits, sets exactly
  its own status flags and summary bit, and clears them.
Requirements and features: REQ-FUNC-004, REQ-FUNC-009, REQ-IF-008, REQ-IF-014; features dev_endpoints, host_channels, dma, irq.
DUT configuration and preconditions: argument ep (build dev_utmi8_axim_epmax, NUM_EP 15) or hc (build host_utmi8_axim_hcmax_ts16,
  NUM_HC 16); plusarg +mem_alias so that the memory model accepts addresses above 1 MB (op WIN checks the upper address bits).
Software flow:
  1. Bring-up of devlib or hostlib; enable all interrupt causes of the instance.
  2. Device: stalled IN, unarmed IN, OUT transfer, IN transfer, endpoint disable; read flags and summaries; clear.
  3. Host: IN with NAK then data, OUT with NAK then ACK, STALL, response with a CRC error then data; read flags; clear.
Stimulus: tokens, data and handshakes of the partner; random payloads.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  DAE-STALL | REQ-FUNC-009 | IN to a stalled endpoint | STALL handshake | TB XH | 192 bit times | other answer
  DAE-NAK | REQ-FUNC-007 | IN to an endpoint that is not armed | NAK handshake and the nak flag | TB XH, P | 400 polls | data or no flag
  DAE-OUT | REQ-FUNC-004, REQ-IF-014 | OUT to an armed endpoint | ACK, done flag, payload in memory at the programmed upper address | TB XH, P, MC, a_axim_win | 400 polls | lost or changed data, wrong address
  DAE-IN | REQ-FUNC-004 | IN to an armed endpoint | the memory payload with the right toggle, done flag | TB XD, P | 400 polls | wrong data or toggle
  DAE-DIS | REQ-IF-008 | software disables an armed endpoint | ep_dis flag and endpoint disabled | TB P | 400 polls | endpoint stays enabled
  DAE-SUM | REQ-IF-008 | flags set | the summary bit of this instance and no other is set; clearing removes it | TB R, P | 400 polls | wrong bit
  DAE-HIN | REQ-FUNC-004 | host IN channel with a NAK first | data stored at the programmed address, done and nak flags | TB XT, XH, P, MC | 900 polls | no retry or wrong data
  DAE-HOUT | REQ-FUNC-004 | host OUT channel with a NAK first | the same packet twice, done flag | TB XT, XD, P | 400 polls | wrong data or toggle
  DAE-HSTALL | REQ-FUNC-009 | STALL answer | channel halts with the stall flag | TB P, R | 400 polls | channel stays enabled
  DAE-HERR | ERR-002 | data with a CRC error, then good data | no acknowledge for the bad packet, xact_err flag, good data stored | TB XT, XH, P, R, MC | 900 polls | bad data stored
Expected outcome: all instances behave alike and independently.
Defect/fault targeted: wrong index decode of flags or buffers, truncated DMA address, summary bit of the wrong instance.
Checker/oracle: USB 2.0 handshakes and toggles; register descriptions of spec/csr/regs_usb2.json; harness operations.
Reproducibility: python env/scripts/regress.py full t_dir_all_ep (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_dir_all_ep in sim/index.csv.
AI-generated candidate (R-117).
"""
import sys

from usb2lib import *
from devlib import *
import hostlib

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
role = sys.argv[2] if len(sys.argv) > 2 else 'ep'
s = Scn('dir_all_ep_%s' % role, seed=seed)
MPS = 64
UPPER = (0xFFF, 0x000, 0xAAA, 0x555, 0xCCC, 0x333, 0xF0F, 0x0F0, 0x800, 0x7FF, 0x001, 0xFFE, 0x5A5, 0xA5A, 0x123, 0xEDC, 0x996)


def window(inst):
    hi = UPPER[inst] << 20
    s.emit('WIN', hi, hi | 0xFFFFF)
    return hi


if role == 'ep':
    ADDR = s.rng.randrange(1, 128)
    s.emit('WD', 60000)
    regions = [(0, 16)] + [(e, 32) for e in range(1, 16)]
    d, _ = dev_bringup(s, address=ADDR, rx_size=0x100, ep_regions=regions)
    ALL = 0x3FF
    for e in range(1, 16):
        s.wraw('epo_ien', e, ALL)
        s.wraw('epi_ien', e, ALL)
        s.idle_bus(100)
        s.w('epi_ctl', e, mps=MPS, type=BULK, stall=1)
        s.idle_bus(100)
        s.chk('DAE-STALL')
        d.in_(e, expect=STALL)
        s.w('epi_ctl', e, mps=MPS, type=BULK)
        s.w1c('epi_int', e, stall=1)
        s.idle_bus(100)
        s.chk('DAE-NAK')
        d.in_(e, expect=NAK)
        s.poll('epi_int', e, tries=400, nak=1)
        s.w1c('epi_int', e, nak=1)
        hi = window(e)
        po = s.rnd(MPS)
        arm_out(s, e, MPS, 1, MPS, hi | 0x02000 | (e << 8), set_d0=1)
        d.tog_out[e] = 0
        s.chk('DAE-OUT')
        d.out(e, po)
        s.poll('epo_int', e, tries=400, done=1)
        s.idle_bus(600)
        s.mc(0x02000 | (e << 8), po)
        s.chk('DAE-SUM')
        s.r('ep_sum_o', flags=1 << e)
        s.poll('irq_raw', tries=400, ep_xfer=1)
        s.w1c('irq_raw', ep_xfer=1)
        s.wraw('epo_int', e, ALL)
        s.poll('ep_sum_o', tries=400, flags=0)
        pi = s.rnd(MPS)
        arm_in(s, e, pi, MPS, hi | 0x08000 | (e << 8), wait=600, set_d0=1)
        d.tog_in[e] = 0
        s.chk('DAE-IN')
        d.in_(e, pi)
        s.poll('epi_int', e, tries=400, done=1)
        s.chk('DAE-SUM')
        s.r('ep_sum_i', flags=1 << e)
        s.wraw('epi_int', e, ALL)
        s.poll('ep_sum_i', tries=400, flags=0)
        arm_in(s, e, pi, MPS, hi | 0x08000 | (e << 8), wait=600)
        s.chk('DAE-DIS')
        s.w('epi_ctl', e, mps=MPS, type=BULK, ep_dis=1)
        s.poll('epi_int', e, tries=400, ep_dis=1)
        s.poll('epi_ctl', e, tries=400, active=0)
        s.w('fifo_ctl', tx_sel=e)
        s.w('fifo_ctl', tx_sel=e, fl_tx=1)
        s.poll('fifo_ctl', fl_tx=0)
        s.wraw('epi_int', e, ALL)
        s.wraw('irq_raw', 0, IRQ_ALL)
        s.idle_bus(100)
else:
    s.emit('WD', 120000)
    hostlib.host_bringup(s)
    ALL = 0x1FFF

    def clear(ch):
        s.wraw('hc_int', ch, ALL)
        s.wraw('irq_raw', 0, IRQ_ALL)
        s.idle_bus(20)

    for ch in range(16):
        dev = (ch * 17 + 5) & 0x7F
        ep = ch
        p = hostlib.DevPartner(s, dev)
        s.wraw('hc_ien', ch, ALL)
        hi = window(ch)
        pi = s.rnd(MPS)
        hostlib.hc_program(s, ch, dev, ep, 1, BULK, MPS, MPS, 1, hi | 0x01000 | (ch << 8), pid=0)
        s.chk('DAE-HIN')
        p.in_hs(ep, NAK)
        p.in_(ep, DATA0, pi)
        s.poll('hc_int', ch, tries=900, done=1)
        s.r('hc_int', ch, nak=1)
        s.idle_bus(600)
        s.mc(0x01000 | (ch << 8), pi)
        s.chk('DAE-SUM')
        s.r('hc_sum', flags=1 << ch)
        s.poll('irq_raw', tries=400, hc_xfer=1)
        clear(ch)
        s.poll('hc_sum', tries=400, flags=0)
        po = s.rnd(MPS)
        s.mw(0x05000 | (ch << 8), po)
        hostlib.hc_program(s, ch, dev, ep, 0, BULK, MPS, MPS, 1, hi | 0x05000 | (ch << 8), pid=0)
        s.chk('DAE-HOUT')
        p.out(ep, DATA0, po, answer=NAK)
        p.out(ep, DATA0, po, answer=ACK)
        s.poll('hc_int', ch, done=1)
        clear(ch)
        hostlib.hc_program(s, ch, dev, ep, 1, BULK, MPS, MPS, 1, hi | 0x09000 | (ch << 8), pid=0)
        s.chk('DAE-HSTALL')
        p.in_hs(ep, STALL)
        s.poll('hc_int', ch, ch_halt=1, stall=1)
        s.r('hc_ctrl', ch, ch_en=0)
        clear(ch)
        pg = s.rnd(MPS)
        hostlib.hc_program(s, ch, dev, ep, 1, BULK, MPS, MPS, 1, hi | 0x0D000 | (ch << 8), pid=0)
        s.chk('DAE-HERR')
        s.xt(IN, dev, ep, hostlib.TMO)
        s.wait(8)
        s.data(DATA0, s.rnd(MPS), crc_flip=0x0010)
        p.in_(ep, DATA0, pg)
        s.poll('hc_int', ch, tries=900, done=1)
        s.r('hc_int', ch, xact_err=1)
        s.idle_bus(600)
        s.mc(0x0D000 | (ch << 8), pg)
        clear(ch)
print(s.save('ops/dir_all_ep_%s_s%d%s.ops' % (role, seed, '')))
