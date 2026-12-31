"""t_host_link: packet borders, aborted transmits and full-speed or low-speed disconnect of a host.

Test ID and title: t_host_link (TEST-066) - slow PHY, OTG Control writes during traffic, aborted transmit, SE0 disconnect
Priority and rationale: P1. Four confirmed bugs of the review of 2026-12-30 (BUG-087, BUG-088, BUG-089, BUG-092).
Purpose: show that each packet leaves as one packet, that an aborted packet is repeated and never reported as done, and that a removed device is seen.
Requirements and features: REQ-IF-003; REQ-FUNC-016; ERR-010; DEC-074. Features host_engine, ulpi, port_ctrl.
DUT configuration and preconditions: builds host_ulpi_axim_ts16 and host_utmi8_axim_ts16; port enabled at the speed of the case.
Software flow:
  1. Bring-up; port reset; the port is enabled at the speed of the case.
  2. Packet and abort cases: program a channel, enable it, poll hc_int, program the next transfer.
  3. Disconnect cases: poll irq_raw.disc, read hport, clear the flags, poll conn for the next device.
Stimulus: argument 2 = case: slowfs_n, slowhs_n (n percent of the transmit cycles without nxt), modefs_n, modehs_n (the same with an OTG
  Control change near each token), abn_ack_w, abn_stall_w (the PHY aborts after n bytes, w bus cycles until the check), discfs, discls,
  discfs_short, discls_short (SE0 of an end of packet, then a removed device).
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  HLK-PKT | REQ-IF-003 | OUT, SETUP and IN transactions with a slow PHY | token and data are separate, complete packets; done = 1 | TB XT, XD, P | 3000 polls | merged packets or no packet
  HLK-FIRST | REQ-FUNC-016 | transaction before the abort | done or ch_halt as answered | TB P | 400 polls | wrong flag
  HLK-ABORT | ERR-010 | transmit aborted by the PHY | no done, ack or stall flag | TB R | read | the old result is reported
  HLK-RETRY | ERR-010 | next opportunity | the same packet again, then done = 1 | TB XT, XD, P | 400 polls | no repeat
  HLK-SHORT | REQ-FUNC-016 | SE0 of 2, 5 and 8 cycles | port stays enabled, disc = 0 | TB R | read | a false disconnect
  HLK-DISC | REQ-FUNC-016 | SE0 longer than 3 us | disc = 1, port_en = 0, port_conn = 0 | TB P, R | 60 polls | no disconnect
  HLK-AGAIN | REQ-FUNC-016 | a device connects again | conn = 1 | TB P | 2000 polls | no connection
Shared checkpoints also reached: HBU-VER, HBU-CONN, HBU-RSTDRV, HBU-CHIRP, HBU-RST50, HBU-RECOV.
Expected outcome: all transactions complete with correct data; one disconnect event for one removed device.
Known gaps (not checked, so not claimed): the full-speed gap between two packets of the host is not checked here; t_host_fs_gap checks it on the UTMI+ builds.
Defect/fault targeted: BUG-087 (packet end lost), BUG-088 (result of the previous transaction), BUG-089 (no SE0 exit), BUG-092 (mode write deadlock).
Checker/oracle: payload bytes chosen by the script, PHY model and USB monitor of the harness.
Reproducibility: cd tests/usb20; python gen_host_link.py 1 slowfs_97 ts16; from verification: python env/scripts/regress.py full t_host_link
Waveform: none (not in the R-283 list).
Evidence: runs of t_host_link in sim/index.csv; review row in docs/testcase_review.csv.
AI-generated candidate (R-117).
"""
import sys
from hostlib import *
case = sys.argv[2]
s = Scn('host_link_' + case, seed=int(sys.argv[1]))
if case.startswith('slow') or case.startswith('mode'):
    fs = 'fs' in case
    s.emit('WD', 60000)
    sp = host_bringup(s, hs=not fs)
    p = DevPartner(s, 0)
    s.emit('TXR', int(case.split('_')[1]))
    s.wait(400)
    for n in range(6 if case.startswith('mode') else 3):
        setup = n == 1
        po = s.rnd(8 if setup else 13)
        s.mw(0x1000, po)
        s.chk('HLK-PKT')
        hc_program(s, 0, 0, 1, 0, CTRL if setup else BULK, 64, len(po), 1, 0x1000, pid=0, setup=int(setup), speed=int(fs))
        if case.startswith('mode'):                  # an OTG Control change while the token is on its way
            s.idle_bus(10 + 23 * n)
            s.w('hport', oc_en=1, vbus_drv=1, sof_en=1, ext_vbus=(n + 1) & 1)
        (p.setup if setup else lambda e, x: p.out(e, DATA0, x))(1, po)
        s.poll('hc_int', 0, done=1, tries=3000)
        s.wraw('hc_int', 0, 0x1FFF)
    pi = s.rnd(24)
    hc_program(s, 1, 0, 2, 1, BULK, 64, 24, 1, 0x2000, pid=0, speed=int(fs), short_end=1)
    p.in_(2, DATA0, pi)
    s.poll('hc_int', 1, done=1, tries=3000)
    s.mc(0x2000, pi)
elif case.startswith('ab'):                          # abAFTER_ack / abAFTER_stall
    after, how = case[2:].split('_')[:2]; W0 = int((case + '_500').split('_')[2])
    s.emit('WD', 60000)
    host_bringup(s)
    p = DevPartner(s, 0)
    p1, p2 = s.rnd(32), s.rnd(64)
    s.mw(0x1000, p1); s.mw(0x1100, p2)
    s.chk('HLK-FIRST')
    hc_program(s, 0, 0, 1, 0, BULK, 64, 32, 1, 0x1000, pid=0)
    p.out(1, DATA0, p1, answer=ACK if how == 'ack' else STALL)
    s.poll('hc_int', 0, **({'done': 1} if how == 'ack' else {'ch_halt': 1}))
    s.w('fifo_ctl', tx_sel=0x10); s.w('fifo_ctl', tx_sel=0x10, fl_tx=1); s.poll('fifo_ctl', fl_tx=0)
    s.idle_bus(200)
    s.emit('AB', int(after))
    s.chk('HLK-ABORT')
    hc_program(s, 1, 0, 2, 0, BULK, 64, 64, 1, 0x1100, pid=0)
    s.idle_bus(W0)                                   # the aborted transaction and the start of its repeat
    s.r('hc_int', 1, done=0, ack=0, stall=0)
    s.emit('FLUSH')
    s.chk('HLK-RETRY')
    p.out(2, DATA0, p2)
    s.poll('hc_int', 1, done=1)
    s.r('hc_xfer', 1, xsize=0, pkt_cnt=0)
elif case.startswith('disc'):                        # discfs, discls, discfs_short
    ls = 'ls' in case; idle = 2 if ls else 1
    s.emit('WD', 60000)
    if not ls:
        host_bringup(s, hs=False)
    else:
        s.w('fifo_rx', start=0, size=0x100); s.w('fifo_hnp', start=0x100, size=0x100); s.w('fifo_hpt', start=0x200, size=0x100)
        s.w('ctrl', core_en=1, dma_en=1); s.w('hport', oc_en=1, vbus_drv=1); s.linestate(2); s.wait(us(105000))
        s.poll('hsts', port_conn=1, tries=2000)
        s.w('hport', oc_en=1, vbus_drv=1, prst=1)
        s.wp(0, mode(0, 0, 0, pd=1), MODE_MASK, 4000); s.emit('LSR', 0, 2)
        s.poll('irq_raw', enum=1, tries=30000)
        s.r('hsts', port_en=1, port_speed=2)
        s.w('hport', oc_en=1, vbus_drv=1, sof_en=1); s.wait(200)
    s.r('hsts', port_en=1, port_conn=1)
    s.wraw('irq_raw', 0, IRQ_ALL)
    s.chk('HLK-SHORT')
    for n in (2, 5, 8):                              # an EOP is no disconnect (the filter is 11 cycles in this build)
        s.linestate(0); s.wait(n); s.linestate(idle); s.wait(60)
    s.r('hsts', port_en=1, port_conn=1); s.r('irq_raw', disc=0)
    if 'short' not in case:
        s.chk('HLK-DISC')
        s.linestate(0); s.wait(80)
        s.poll('irq_raw', disc=1, tries=60)
        s.r('hsts', port_en=0, port_conn=0)
        s.w1c('irq_raw', disc=1)
        s.chk('HLK-AGAIN')
        s.linestate(1); s.wait(us(105000))
        s.poll('irq_raw', conn=1, tries=2000)
        s.r('hsts', port_conn=1)
else:
    raise SystemExit('unknown case')
print(s.save('ops/host_link_%s_s%s.ops' % ('_'.join(sys.argv[2:]), sys.argv[1])))
