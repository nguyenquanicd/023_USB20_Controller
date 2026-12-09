"""t_dir_abort_tx: aborting a transmit transfer that is larger than its FIFO region must not stop the other transmitters.

Test ID and title: t_dir_abort_tx - abort of a long IN transfer (device) or of a long OUT channel (host), then traffic on another one
Priority and rationale: P1. Software aborts transfers on time-outs, STALL and reconfiguration; if the abort leaves the shared transmit DMA
  busy, the whole IP stops sending until reset.
Purpose: show that after the abort another endpoint or channel sends its own data and the aborted one sends only new data.
Requirements and features: REQ-FUNC-004, REQ-FUNC-009, REQ-IF-014; features dev_endpoints, host_channels, dma.
DUT configuration and preconditions: argument dev (build dev_utmi8_axim) or host (build host_utmi8_axim_ts16); second argument is the
  size in bytes of the aborted transfer: 192 fits in the FIFO region (control case); 1024 (device, region of 256 bytes) and 4096 (host,
  region of 1024 bytes) do not. The host build also takes the argument ts16.
Software flow:
  1. Bring-up of devlib or hostlib (IN regions of 64 words per endpoint).
  2. Device: arm IN endpoint 1 with SIZE bytes, one IN token, ep_dis, wait for the flag, flush region 1. Arm endpoint 2 with 64 bytes,
     IN token. Arm endpoint 1 again with 64 new bytes, IN token.
  3. Host: OUT channel 0 with SIZE bytes, the device answers the first packet with STALL (channel halts), flush the host region.
     OUT channel 1 with 64 bytes.
Stimulus: tokens and handshakes of the partner; random payloads.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  DAB-FIRST | REQ-FUNC-004 | first packet of the long transfer | the first 64 bytes of the buffer | TB XD or XT, XD | 400 polls | wrong data
  DAB-ABORT | REQ-FUNC-009 | ep_dis, or STALL from the device | flag set, endpoint inactive or channel disabled | TB P, R | 400 polls | stays active
  DAB-FLUSH | REQ-IF-008 | flush of the transmit region | fl_tx reads 0 | TB P | 400 polls | flush never ends
  DAB-OTHER | REQ-FUNC-004 | 64 byte transfer on another endpoint or channel | its own data on the bus and the done flag | TB XD, P | 400 polls | NAK, no packet or other data
  DAB-AGAIN | REQ-FUNC-004 | device: endpoint 1 armed again with new data | the new data, not data of the aborted transfer | TB XD, P | 400 polls | stale data
Expected outcome: USB 2.0 data as programmed; the CSR description of ep_dis ("Write 1 to abort a transfer").
Defect/fault targeted: transmit DMA job that is not ended by an abort.
Checker/oracle: payloads of this generator; harness operations.
Reproducibility: python env/scripts/regress.py full t_dir_abort_tx (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_dir_abort_tx in sim/index.csv; BUG-054 of docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys

from usb2lib import *
from devlib import *
import hostlib

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
role = sys.argv[2] if len(sys.argv) > 2 else 'dev'
size = int(sys.argv[3]) if len(sys.argv) > 3 else 1024
s = Scn('dir_abort_tx_%s_%d' % (role, size), seed=seed)
MPS = 64

if role == 'dev':
    s.emit('WD', 20000)
    d, _ = dev_bringup(s, address=5)
    long = s.rnd(size)
    arm_in(s, 1, long, MPS, 0x10000, wait=900, set_d0=1)
    d.tog_in[1] = 0
    s.chk('DAB-FIRST')
    d.in_(1, long[:MPS])
    s.idle_bus(400)
    s.chk('DAB-ABORT')
    s.w('epi_ctl', 1, mps=MPS, type=BULK, ep_dis=1)
    s.poll('epi_int', 1, tries=400, ep_dis=1)
    s.poll('epi_ctl', 1, tries=400, active=0)
    s.chk('DAB-FLUSH')
    s.w('fifo_ctl', tx_sel=1)
    s.w('fifo_ctl', tx_sel=1, fl_tx=1)
    s.poll('fifo_ctl', fl_tx=0)
    s.wraw('epi_int', 1, 0x3FF)
    other = s.rnd(MPS)
    arm_in(s, 2, other, MPS, 0x20000, wait=900, set_d0=1)
    d.tog_in[2] = 0
    s.chk('DAB-OTHER')
    d.in_(2, other)
    s.poll('epi_int', 2, tries=400, done=1)
    again = s.rnd(MPS)
    arm_in(s, 1, again, MPS, 0x30000, wait=900, set_d0=1)
    d.tog_in[1] = 0
    s.chk('DAB-AGAIN')
    d.in_(1, again)
    s.poll('epi_int', 1, tries=400, done=1)
else:
    s.emit('WD', 20000)
    hostlib.host_bringup(s)
    p = hostlib.DevPartner(s, 9)
    long = s.rnd(size)
    s.mw(0x10000, long)
    hostlib.hc_program(s, 0, 9, 1, 0, BULK, MPS, size, -(-size // MPS), 0x10000, pid=0)
    s.chk('DAB-FIRST')
    p.out(1, DATA0, long[:MPS], answer=STALL)
    s.chk('DAB-ABORT')
    s.poll('hc_int', 0, tries=400, ch_halt=1, stall=1)
    s.r('hc_ctrl', 0, ch_en=0)
    s.chk('DAB-FLUSH')
    s.w('fifo_ctl', tx_sel=0x10)
    s.w('fifo_ctl', tx_sel=0x10, fl_tx=1)
    s.poll('fifo_ctl', fl_tx=0)
    s.wraw('hc_int', 0, 0x1FFF)
    other = s.rnd(MPS)
    s.mw(0x20000, other)
    hostlib.hc_program(s, 1, 9, 2, 0, BULK, MPS, MPS, 1, 0x20000, pid=0)
    s.chk('DAB-OTHER')
    p.out(2, DATA0, other, answer=ACK)
    s.poll('hc_int', 1, tries=400, done=1)
print(s.save('ops/dir_abort_tx_%s_%d_s%d.ops' % (role, size, seed)))
