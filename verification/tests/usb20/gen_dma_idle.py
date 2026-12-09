"""t_dma_idle: the DMA idle status bits and their interrupt causes.

Test ID and title: t_dma_idle - u2_sts.rx_idle and tx_idle, causes rx_idle and tx_idle (TEST-041)
Priority and rationale: P1. Software reads or frees a buffer when the idle bit reads 1; a bit that rises early gives corrupted data.
Purpose: show that rx_idle reads 0 while received data is on its way to memory, that memory is complete when it reads 1, that tx_idle
  follows the fetch of transmit data, and that each busy-to-idle change sets its interrupt cause.
Requirements and features: REQ-FUNC-044, REQ-REG-006, REQ-IF-008; features dma, interrupts; DEC-052.
DUT configuration and preconditions: argument dev (build dev_utmi8_axim) or host (build host_utmi8_axim_ts16, extra argument ts16).
Software flow:
  1. Bring-up of devlib or hostlib; enable only the cause under test in u2_irq_en when o_int_usb is checked.
  2. Receive 512 bytes (device OUT endpoint 1 or host IN channel 0); read u2_sts at once; poll rx_idle; compare memory; clear the cause.
  3. Transmit 1024 bytes into a region of 256 bytes (device IN endpoint 1) or 512 bytes (host OUT channel 1); read u2_sts at once; poll
     tx_idle; clear the cause; let the partner take the data.
  4. Raise both causes through u2_irq_inj and clear them.
Stimulus: tokens and data of the partner; random payloads.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  DIDL-RESET | REQ-FUNC-044 | after bring-up, no transfer | rx_idle = 1 and tx_idle = 1 | TB R | one APB access | a bit reads 0 at rest
  DIDL-RXBUSY | REQ-FUNC-044 | read right after the handshake of a 512 byte packet | rx_idle = 0 | TB R | one APB access | idle while data is on its way
  DIDL-RXDONE | REQ-FUNC-044 | rx_idle polled to 1 | every byte is in memory | TB P, MC | 400 polls | a byte missing when the bit is 1
  DIDL-RXIRQ | REQ-IF-008 | cause rx_idle enabled | irq_raw.rx_idle and irq_sts.rx_idle set, o_int_usb high, low after the write of 1 | TB R, WP | 2000 cycles | no interrupt or not cleared
  DIDL-TXBUSY | REQ-FUNC-044 | read right after the channel or endpoint is armed | tx_idle = 0 | TB R | one APB access | idle while memory is read
  DIDL-TXDONE | REQ-FUNC-044, REQ-IF-008 | tx_idle polled to 1 | cause set, o_int_usb high when enabled; the data on the bus is the buffer | TB P, R, WP, XD | 400 polls | missing cause or wrong data
  DIDL-INJ | REQ-REG-006 | 1 written to bits 25 and 26 of u2_irq_inj | both raw flags set | TB R | one APB access | a flag does not rise
Expected outcome: as specified in section 11.2 (release of DMA buffers).
Defect/fault targeted: done or idle reported before the AXI write response (BUG-058); cause not connected.
Checker/oracle: payloads of this generator and the harness memory model.
Reproducibility: python env/scripts/regress.py full t_dma_idle (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_dma_idle in sim/index.csv; BUG-058 of docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys

from usb2lib import *
from devlib import *
import hostlib

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
role = sys.argv[2] if len(sys.argv) > 2 else 'dev'
s = Scn('dma_idle_%s' % role, seed=seed)
MPS = 512
CAUSE_RX, CAUSE_TX = 1 << 25, 1 << 26


def irq_check(name, mask):
    """The enabled cause drives the interrupt line and the write of 1 releases it."""
    s.r('irq_raw', **{name: 1})
    s.wraw('irq_en', 0, mask)
    s.r('irq_sts', **{name: 1})
    s.wp(1, 1, 1, 2000)
    s.w1c('irq_raw', **{name: 1})
    s.r('irq_raw', **{name: 0})
    s.wp(1, 0, 1, 2000)
    s.wraw('irq_en', 0, 0)


s.emit('WD', 20000)
if role == 'dev':
    d, _ = dev_bringup(s, address=5)
else:
    hostlib.host_bringup(s)
    p = hostlib.DevPartner(s, 9)
s.wraw('irq_en', 0, 0)
s.chk('DIDL-RESET')
s.r('sts', rx_idle=1, tx_idle=1)

# receive
data = s.rnd(MPS)
s.wraw('irq_raw', 0, CAUSE_RX | CAUSE_TX)
if role == 'dev':
    arm_out(s, 1, MPS, 1, MPS, 0x40000, set_d0=1)
    d.tog_out[1] = 0
    d.out(1, data)
else:
    hostlib.hc_program(s, 0, 9, 1, 1, BULK, MPS, MPS, 1, 0x40000, pid=0)
    p.in_(1, DATA0, data)
s.chk('DIDL-RXBUSY')
s.r('sts', rx_idle=0)
s.chk('DIDL-RXDONE')
s.poll('sts', tries=400, rx_idle=1)
s.mc(0x40000, data)
s.chk('DIDL-RXIRQ')
irq_check('rx_idle', CAUSE_RX)

# transmit
s.wraw('irq_raw', 0, CAUSE_RX | CAUSE_TX)
if role == 'dev':
    data = s.rnd(1024)
    s.mw(0x10000, data)
    s.w('epi_dma', 1, addr=0x10000)
    s.w('epi_xfr', 1, xsize=1024, pkt_cnt=16)
    s.w('epi_ctl', 1, mps=64, type=BULK, ep_en=1, set_d0=1)
    d.tog_in[1] = 0
else:
    data = s.rnd(MPS)
    s.mw(0x10000, data)
    hostlib.hc_program(s, 1, 9, 2, 0, BULK, MPS, MPS, 1, 0x10000, pid=0)
s.chk('DIDL-TXBUSY')
s.r('sts', tx_idle=0)
if role == 'host':
    p.out(2, DATA0, data)
s.chk('DIDL-TXDONE')
s.poll('sts', tries=400, tx_idle=1)
irq_check('tx_idle', CAUSE_TX)
if role == 'dev':
    s.idle_bus(600)
    for k in range(16):
        d.in_(1, data[64 * k:64 * k + 64])
        s.idle_bus(300)
    s.poll('epi_int', 1, tries=400, done=1)
else:
    s.poll('hc_int', 1, tries=400, done=1)
s.poll('sts', tries=400, tx_idle=1)

# injection
s.chk('DIDL-INJ')
s.wraw('irq_raw', 0, CAUSE_RX | CAUSE_TX)
s.r('irq_raw', rx_idle=0, tx_idle=0)
s.wraw('irq_inj', 0, CAUSE_RX | CAUSE_TX)
s.r('irq_raw', rx_idle=1, tx_idle=1)
s.wraw('irq_inj', 0, 0)
s.wraw('irq_raw', 0, CAUSE_RX | CAUSE_TX)
s.r('irq_raw', rx_idle=0, tx_idle=0)
print(s.save('ops/dma_idle_%s_s%d.ops' % (role, seed)))
