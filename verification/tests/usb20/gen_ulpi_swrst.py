"""t_ulpi_swrst: software reset while the ULPI link is in the middle of a bus transaction, or while the PHY sleeps.

Test ID and title: t_ulpi_swrst (TEST-046) - u2_ctrl.swrst leaves the ULPI bus and the PHY registers in order at every moment
Priority and rationale: P1. swrst is the error recovery step S18. A reset of the ULPI adapter in the middle of a transaction leaves the
  PHY with a wrong Function Control value or a hung bus that only a PHY reset recovers (BUG-064).
Purpose: show that swrst written during a mode register write, a data packet, a PHY register read, or in low power lets the device come
  back to high speed and send correct data.
Requirements and features: REQ-RESET-001; REQ-IF-003, 011; DEC-054. Features ulpi, soft_reset, low_power.
DUT configuration and preconditions: build dev_ulpi_axim; high-speed device at address 5, endpoint 1 IN.
Software flow (step S18 of section 11.2, then the sequence restarts):
  1. The event of the case (argument): fc = write core_en = 0; tx = an IN token; acc = start a u2_phy_acc read; lp = suspend.
  2. After <gap> CLK-BUS cycles write core_en = 0 and swrst = 1; poll swrst = 0.
  3. core_en = 1, soft connect, bus reset, set the address, arm the endpoint again.
Stimulus: argument fc gaps 0 to 8; tx gaps 0, 12, 24, 48; acc gaps 0, 4, 8; lp gaps 0, 6, 20.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  USR-TRAFFIC | REQ-FUNC-004 | one IN transfer before the first reset | correct data and toggle | TB XD | 400 CLK-PHY | wrong data
  USR-DONE | REQ-RESET-001 | swrst = 1 | swrst reads 0 | TB P | 400 polls | the reset does not finish
  USR-ACC | OP-020 | reset during a PHY register read | start and busy fall | TB P | 400 polls | the access never ends
  USR-MODE | DEC-054 | core_en = 1 after the reset | the PHY shows the full-speed device row | TB WP | 2000 cycles | a register write was lost or the bus hangs
  USR-AFTER | DEC-054 | IN transfer after the bus reset | high speed, the new data | TB XD | 400 CLK-PHY | no answer or wrong data
  USR-CLEAN | REQ-ERR-001 | end of the test | irq_raw fifo_ovf, fifo_udf, dma_err all 0 | TB R | end | an error flag set
  a_phy_row, a_ulpi_bus | DEC-048, ULPI 1.1 | every CLK-PHY cycle | a defined PHY row; no command to a sleeping PHY | TB assertions | always | 00h in Function Control, command in low power
Shared checkpoints also reached: DBU-VER, DBR-CHIRP, DBR-HS, DBU-ENUM.
Expected outcome: after every reset the device enumerates again and sends exactly the new data.
Defect/fault targeted: ULPI adapter reset by swrst (BUG-064); a sleeping PHY not woken before its registers are written.
Checker/oracle: bytes written by the script itself, ULPI PHY model with its bus rules, harness PHY row assertion.
Known gaps: the PHY model keeps its clock in low power; host role not exercised.
Reproducibility: cd tests/usb20; python gen_ulpi_swrst.py SEED fc|tx|acc|lp; from verification:
  python env/scripts/regress.py full t_ulpi_swrst
Waveform: none (not in the R-283 list).
Evidence: runs of t_ulpi_swrst in sim/index.csv; review row in docs/testcase_review.csv.
AI-generated candidate (R-117).
"""
import sys
from devlib import *

seed = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 1
CASE = next(a for a in sys.argv[1:] if a in ('fc', 'tx', 'acc', 'lp'))
GAPS = {'fc': range(9), 'tx': (0, 12, 24, 48), 'acc': (0, 4, 8), 'lp': (0, 6, 20)}[CASE]
s = Scn('ulpi_swrst_%s' % CASE, seed=seed)
ADDR = 5
MPS = 64
s.emit('WD', 100000)
d, _ = dev_bringup(s, address=ADDR)
addr = 0x10000


def send(checkpoint):
    global addr
    data = s.rnd(MPS)
    arm_in(s, 1, data, MPS, addr, wait=900, set_d0=1)
    addr += 0x400
    d.tog_in[1] = 0
    s.chk(checkpoint)
    d.in_(1, data)
    s.poll('epi_int', 1, done=1)
    s.w('epi_int', 1, done=1)
    s.idle_bus(200)


send('USR-TRAFFIC')
for gap in GAPS:
    if CASE == 'tx':                  # arm while the SOFs still run: without SOFs the device leaves high speed
        arm_in(s, 1, s.rnd(MPS), MPS, addr, wait=900, set_d0=1)
        addr += 0x400
    s.emit('SG', 0, 0)
    if CASE == 'lp':                  # the device suspends and the link puts the PHY into low power
        s.linestate(0)                                         # high-speed idle is SE0 (BUG-077)
        s.wp(0, mode(1, 1, 0), MODE_MASK, us(3125) + 400)      # reversion to full speed after 3 ms, then the pull-up gives J
        s.linestate(1)
        s.poll('irq_raw', tries=4000, suspend=1)
        s.idle_bus(1500)
    s.idle_bus(100 if CASE == 'tx' else 600)
    if CASE == 'fc':
        s.w('ctrl', core_en=0, dma_en=1, ahb_err_stop=1)
    elif CASE == 'tx':
        s.token(IN, ADDR, 1)
    elif CASE == 'acc':
        s.w('phy_acc', reg_addr=0x04, rd_wr=0, start=1)
    if gap:
        s.idle_bus(gap)
    s.w('ctrl', core_en=0, dma_en=1, ahb_err_stop=1, swrst=1)
    s.chk('USR-DONE')
    s.poll('ctrl', tries=400, swrst=0)
    s.idle_bus(1000)
    s.emit('FLUSH')
    if CASE == 'acc':
        s.chk('USR-ACC')
        s.poll('phy_acc', tries=400, start=0, busy=0)
    s.linestate(1)
    s.w('dctrl', dev_addr=0, soft_conn=0)
    s.idle_bus(600)
    s.w('ctrl', core_en=1, dma_en=1, ahb_err_stop=1)
    s.chk('USR-MODE')
    s.wp(0, mode(1, 0, 1), MODE_MASK, 2000)
    s.w('dctrl', dev_addr=0, soft_conn=1)
    s.idle_bus(400)
    dev_bus_reset(s)
    s.emit('FLUSH')
    s.emit('SG', 1, 300)
    s.w('dctrl', dev_addr=ADDR, soft_conn=1)
    s.idle_bus(400)
    d.addr = ADDR
    s.wraw('irq_raw', 0, IRQ_ALL)
    send('USR-AFTER')

s.chk('USR-CLEAN')
s.r('irq_raw', fifo_ovf=0, fifo_udf=0, dma_err=0)
print(s.save('ops/ulpi_swrst_%s_s%d.ops' % (CASE, seed)))
