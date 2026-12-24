"""t_dev_longchirp: high-speed device during the chirp sequence of a full-length host reset.

Test ID and title: t_dev_longchirp - no suspend while the host keeps chirping, suspend after real idle (TEST-059)
Priority and rationale: P1. The host sends K and J until 100 to 500 us before the end of a reset of 10 to 50 ms. Before BUG-077 only
  packets restarted the idle timer, so the device suspended 3 ms after its handshake, still inside the reset.
Purpose: show that a device that has seen the host chirps stays in high-speed operation, not suspended, until the end of a 50 ms reset
  and that it still reverts to full speed and suspends after 3 ms of real idle.
Requirements and features: REQ-FUNC-013, REQ-FUNC-018; USB 2.0 7.1.7.5, 7.1.7.6; DEC-068; features hs_chirp, suspend_resume.
DUT configuration and preconditions: real-timer builds dev_utmi8_axim_ts1 (argument ts1) and dev_utmi16_axim_ts1 (ts1 w16).
  Argument j: LineState is J for the whole sequence, what a PHY in high-speed operation reports for a line that is not at rest.
  Argument kj: LineState alternates every 50 us.
Software flow:
  1. fifo_rx, core_en, soft_conn; bus reset with the handshake; busrst and enum cleared.
  2. 46 ms of host chirps, SE0 for the last 300 us, then idle; irq_raw, sts and dsts read.
  3. Idle of 3 ms: full-speed row; J: suspend.
Stimulus: LineState of the host chirps and of the idle bus.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  DLC-ACTIVE | REQ-FUNC-018, REQ-FUNC-013 | host chirps | every 2 ms: high-speed row with SuspendM high, TXValid 0 | TB XP | during 46 ms | the device reverts or suspends
  DLC-END | REQ-FUNC-013 | end of the reset | irq_raw suspend, resume and busrst 0; sts.suspended 0 and high speed; no second chirp | TB R, XN | 300 us | spurious events or a new handshake
  DLC-IDLE | REQ-FUNC-018 | SE0 since the last chirp | full-speed row 3.0 to 3.125 ms after the last chirp, then suspend on J | TB WP, TC, P | 3.125 ms and 10 ms | early, late or no suspend
Shared checkpoints also reached: DBR-CHIRP, DBR-HS.
Expected outcome: no low-power entry inside the reset; normal suspend afterwards.
Defect/fault targeted: BUG-077.
Checker/oracle: USB 2.0 7.1.7.5 and 7.1.7.6 timing in this script; pin and register checks of the harness.
Reproducibility: python env/scripts/regress.py full t_dev_longchirp (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_dev_longchirp in sim/index.csv; BUG-077 of docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys

from usb2lib import *
from devlib import *

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
kj = 'kj' in sys.argv
s = Scn('dev_longchirp', seed=seed)
SUSP_N = 1 << 5                                            # suspend_n bit of pin group 0
SE0, J, K = 0, 1, 2

s.emit('WD', 900000)
s.w('fifo_rx', start=0, size=0x100)
s.wraw('irq_en', 0, IRQ_ALL)
s.w('ctrl', core_en=1)
s.w('dctrl', dev_addr=0, soft_conn=1)
s.idle(400)
speed = dev_bus_reset(s)
assert speed == 'hs' and TS == 1
s.poll('irq_raw', busrst=1, enum=1)
s.emit('FLUSH')
s.wraw('irq_raw', 0, IRQ_ALL)
s.xn(1)

s.chk('DLC-ACTIVE')
for i in range(920):                                       # 46 ms in chirps of 50 us, the last one is J
    s.linestate(K if kj and i % 2 == 0 else J)
    s.wait(us(50))
    if i % 40 == 39:
        s.xp(0, mode(0, 0, 0) | SUSP_N, MODE_MASK | SUSP_N)
        s.xp(3, 0, 1)
s.linestate(SE0)
s.emit('TM')
s.wait(us(300))
s.chk('DLC-END')
s.xp(0, mode(0, 0, 0) | SUSP_N, MODE_MASK | SUSP_N)
s.xn(1)
s.r('irq_raw', suspend=0, resume=0, busrst=0)
s.r('sts', suspended=0, speed=0)

s.chk('DLC-IDLE')
s.wp(0, mode(1, 1, 0), MODE_MASK, us(3125))                # real idle: full-speed termination
s.emit('TC', us(3000) - 12, us(3125) + 12)
s.linestate(J)
s.wp(0, mode(1, 1, 0), MODE_MASK | SUSP_N, us(7000))
s.poll('irq_raw', suspend=1)
s.r('sts', suspended=1)
print(s.save('ops/dev_longchirp_%s%s_s%d.ops' % ('kj' if kj else 'j', '_w16' if W == 16 else '', seed)))
