"""t_host_chirp: high-speed detection handshake of a host port reset with real USB timing.

Test ID and title: t_host_chirp - device chirp early, late and long, host chirp length, second reset (TEST-058)
Priority and rationale: P1. Before BUG-076 the host listened only 3.0 to 5.5 ms after the start of the reset, chirped over the device
  chirp, stopped after 0.65 ms and kept the pair count of the reset before (review PB-34, PB-35, PB-36).
Purpose: show that a device chirp K anywhere from the start of the reset to 7.0 ms is detected, that the host is silent while the
  device chirps, starts within 100 us of its end, sends K and J without a gap until 100 to 500 us before the end of the reset, and
  that the speed of each reset depends on its own handshake.
Requirements and features: REQ-FUNC-012, REQ-FUNC-011; USB 2.0 7.1.7.5; DEC-067; feature hs_chirp.
DUT configuration and preconditions: real-timer builds host_utmi8_axim_ts1 (argument ts1) and host_utmi16_axim_ts1 (ts1 w16); one case
  per run (early, late, long, again, stale). LineState is driven by this script.
Software flow:
  1. core_en, port power, full-speed device attached, debounce of 100 ms, conn cleared.
  2. hport.prst; device chirp K: early 5 us to 1.1 ms; late 5.8 to 6.9 ms; long 5 us to 6.9 ms; again: early, then a second reset with
     a chirp at 3.5 ms; stale: a reset with a chirp, then a second reset without one.
  3. Poll irq_raw.enum, read hsts, clear the events.
Stimulus: LineState SE0 and K of the attached device.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  HCH-QUIET | REQ-FUNC-012 | device chirp K on the line | TXValid 0 at ten points of the chirp | TB XP | during the chirp | the host chirps over the device
  HCH-START | REQ-FUNC-012 | end of the device chirp | TXValid 1 | TB WP | 100 us (TWTDCH) | the chirp was missed or the answer is late
  HCH-SEQ | REQ-FUNC-012 | host chirp | alternating K and J without a gap, length up to 700 us less than the rest of the reset, each chirp 40 to 60 us by the transition count | TB XK | 60 ms | sequence too short or with a gap
  HCH-END | REQ-FUNC-012, REQ-FUNC-011 | end of the sequence | enum after 100 to 500 us (TDCHSE0), port_en 1, port_speed high | TB TC, P, R | 60 ms | wrong end time or speed
  HCH-NONE | REQ-FUNC-012 | reset without a device chirp after one with a chirp | port_speed full, full-speed row, nothing sent | TB XN, R, WP | 60 ms | speed of the reset before
Expected outcome: every legal device chirp gives high speed; no chirp gives full speed.
Defect/fault targeted: BUG-076.
Checker/oracle: USB 2.0 7.1.7.5 timing in this script; pin, packet and register checks of the harness.
Reproducibility: python env/scripts/regress.py full t_host_chirp (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_host_chirp in sim/index.csv; BUG-076 of docs/bugs.md.
AI-generated candidate (R-117).
"""
import sys
from hostlib import *
from usb2lib import TS

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
case = next(a for a in ('early', 'late', 'long', 'again', 'stale') if a in sys.argv)
s = Scn('host_chirp_' + case, seed=seed)
ROW = mode(0, 0, 0, pd=1)


def reset(k_at, k_len):
    """Port reset; device chirp K from k_at for k_len us after T0 (None: no chirp). Checks the handshake and the speed."""
    s.w('hport', oc_en=1, vbus_drv=1, prst=1)
    s.wp(0, ROW, 0b11011100, 4000)                       # high-speed terminations: SE0 on the bus
    s.linestate(0)
    if k_at is None:
        s.chk('HCH-NONE')
        s.poll('irq_raw', enum=1, tries=us(60000) // 5)
        s.xn(1)
        s.r('hsts', port_en=1, port_speed=1)
        s.wp(0, mode(1, 1, 0, pd=1), MODE_MASK, 10)
    else:
        s.wait(us(k_at))
        s.linestate(2)
        s.chk('HCH-QUIET')
        for _ in range(10):                              # the host does not drive while the device chirps
            s.wait(us(k_len) // 10)
            s.xp(3, 0, 1)
        s.xn(1)
        s.linestate(0)
        s.chk('HCH-START')
        s.wp(3, 1, 1, us(100))                           # TWTDCH
        s.chk('HCH-SEQ')
        dur = 50000 - k_at - k_len                       # us left of the reset
        s.xk(us(dur - 700) * W // 8, us(dur) * W // 8, dur // 60 - 12, us(60000))
        s.emit('TM')
        s.chk('HCH-END')
        s.poll('irq_raw', enum=1, tries=us(60000) // 5)
        s.emit('TC', us(100), us(500))                   # TDCHSE0
        s.r('hsts', port_en=1, port_speed=0)
    s.w1c('irq_raw', busrst=1, enum=1)


s.emit('WD', 900000)
s.wraw('irq_en', 0, IRQ_ALL)
s.w('ctrl', core_en=1)
s.w('hport', oc_en=1, vbus_drv=1)
s.linestate(1)
s.wait(us(105000))
s.poll('hsts', port_conn=1, tries=2000)
s.w1c('irq_raw', conn=1)
if case == 'early':
    reset(5, 1100)
elif case == 'late':
    reset(5800, 1100)
elif case == 'long':
    reset(5, 6900)
elif case == 'again':
    reset(5, 1100)
    reset(3500, 1200)
else:                                                    # first reset with a chirp at 3.3 ms (no checks), second without a chirp
    s.w('hport', oc_en=1, vbus_drv=1, prst=1)
    s.wp(0, ROW, 0b11011100, 4000)
    s.linestate(0); s.wait(us(3300)); s.linestate(2); s.wait(us(1100)); s.linestate(0)
    s.poll('irq_raw', enum=1, tries=us(60000) // 5)
    s.r('hsts', port_en=1, port_speed=0)
    s.emit('FLUSH')
    s.w1c('irq_raw', busrst=1, enum=1)
    reset(None, 0)
print(s.save('ops/host_chirp_%s%s_s%d.ops' % (case, '_w16' if W == 16 else '', seed)))
