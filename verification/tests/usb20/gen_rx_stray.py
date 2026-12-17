"""t_rx_stray: a byte with RXValid and no RXActive is ignored and reported as a PID error.

Test ID and title: t_rx_stray - receive bytes outside RXActive (TEST-047)
Priority and rationale: P2. A non-compliant PHY or a glitch on RXValid must not start a packet; before BUG-065 one stray byte made the
  link take the PID of the next real packet as payload, so that packet was lost.
Purpose: show that stray bytes (a DATA0 PID alone, then three bytes that look like an OUT token) neither start a packet nor shift the
  next real packet, and that each stray burst sets irq_raw.pid_err.
Requirements and features: REQ-IF-001, REQ-ERR-001; HDS section 6.3 (row "RXValid without RXActive"); DEC-055; feature link_rx.
DUT configuration and preconditions: UTMI+ device builds dev_utmi8_axim, dev_utmi8_axim_pipe, dev_utmi16_axim (argument w16).
Software flow:
  1. Bring-up of devlib with address 5; clear irq_raw; arm OUT endpoint 1 for two 64-byte packets at 0x40000.
  2. The PHY drives the byte C3h with RXValid = 1 and RXActive = 0, then the partner sends OUT + DATA0 at once.
  3. The PHY drives E1h 05h 08h (an OUT token to address 5) outside RXActive, then the partner sends OUT + DATA1.
  4. Compare memory and the done flag.
Stimulus: op STRAY of the harness (tb_usb2_utmi_axim.sv); random payloads.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  RXS-REST | REQ-ERR-001 | after bring-up and the clear | irq_raw.pid_err = 0 | TB R | one APB access | a PID error without a stray byte
  RXS-PID | HDS 6.3, REQ-IF-001 | C3h outside RXActive, then OUT + DATA0 | the device answers ACK; irq_raw.pid_err = 1 | TB XH, GAP, P | 50 polls | no ACK (packet lost) or no PID error
  RXS-TOK | HDS 6.3, REQ-IF-001 | E1h 05h 08h outside RXActive, then OUT + DATA1 | ACK; irq_raw.pid_err = 1 again after its clear | TB XH, GAP, P | 50 polls | no ACK or no PID error
  RXS-DATA | REQ-FUNC-004 | end of both packets | memory holds both payloads; epo_int.done | TB P, MC | 400 polls | a byte wrong or done missing
Expected outcome: both packets are received as if no stray byte had been driven; each stray burst counts as a PID error.
Defect/fault targeted: BUG-065 (m_usb2_lnkrx took RXValid alone as the start of a packet).
Checker/oracle: payloads of this generator, the harness memory model and the handshake checks.
Reproducibility: python env/scripts/regress.py full t_rx_stray (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_rx_stray in sim/index.csv; BUG-065 of docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys

from usb2lib import *
from devlib import *

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
s = Scn('rx_stray', seed=seed)
MPS = 64

s.emit('WD', 20000)
d, _ = dev_bringup(s, address=5)
s.wraw('irq_raw', 0, IRQ_ALL)
s.chk('RXS-REST')
s.r('irq_raw', pid_err=0)
arm_out(s, 1, 2 * MPS, 2, MPS, 0x40000, set_d0=1)
d.tog_out[1] = 0
p1, p2 = s.rnd(MPS), s.rnd(MPS)

s.chk('RXS-PID')
s.emit('STRAY', 1, 0xC3)                                   # DATA0 PID outside a packet
d.out(1, p1)
s.poll('irq_raw', tries=50, pid_err=1)                  # the event crosses from CLK-PHY first
s.w1c('irq_raw', pid_err=1)
s.r('irq_raw', pid_err=0)

s.chk('RXS-TOK')
s.emit('STRAY', 3, 0xE1, 0x05, 0x08)                       # bytes of an OUT token to address 5, outside a packet
d.out(1, p2)
s.poll('irq_raw', tries=50, pid_err=1)                  # the event crosses from CLK-PHY first
s.w1c('irq_raw', pid_err=1)

s.chk('RXS-DATA')
s.poll('epo_int', 1, tries=400, done=1)
s.poll('sts', tries=400, rx_idle=1)
s.mc(0x40000, p1 + p2)
tag = '_w16' if W == 16 else ''
print(s.save('ops/rx_stray%s_s%d.ops' % (tag, seed)))
