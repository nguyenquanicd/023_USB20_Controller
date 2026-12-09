"""t_dir_reg_sweep: every instance of every software register in the maximum-count builds.

Test ID and title: t_dir_reg_sweep - bank decode, storage of every writable field and interrupt injection over all endpoint, channel and window instances
Priority and rationale: P2. t_dir_csr_regs covers the first and last instance of the 4-endpoint device only; a decode or storage fault of a
  middle instance, of a channel register or of a high address bit would pass every other test.
Purpose: show that each writable field of each instance holds four bit patterns independently of the other instances, that reserved bits
  read 0, that a write to one instance does not change another, and that every global interrupt cause can be injected, masked, read and
  cleared.
Requirements and features: REQ-REG-001, REQ-REG-002, REQ-IF-008; features csr, irq.
DUT configuration and preconditions: argument ep (build dev_utmi8_axim_epmax, NUM_EP 15), hc (build host_utmi8_axim_hcmax_ts16, NUM_HC 16)
  or dma (build dev_utmi8_axis_ch16, 16 DMA channels); after reset, core not enabled, no bus traffic.
Software flow:
  1. For each pattern (all ones, 0xAAAAAAAA, 0x55555555, a seeded word, zero): write every instance with a value that differs per instance.
  2. Read every instance back and compare the writable fields and the reserved bits.
  3. Write irq_inj; read irq_raw and irq_sts for irq_en 0 and all ones; clear irq_raw.
Stimulus: APB writes only; command bits (rwi fields of control registers) are written 0.
Functional checkpoints and assertions (R-286; ID | requirement | trigger | expected | checker | deadline | fails when):
  DRS-ONES | REQ-REG-002 | all instances written with ones | every writable field reads ones, reserved bits 0 | TB R | one APB read each | a bit is lost or a reserved bit reads 1
  DRS-ALT | REQ-REG-002 | alternating patterns with the instance number mixed in | every instance reads its own value | TB R | one APB read each | two instances alias or a bit is stuck
  DRS-ZERO | REQ-REG-002 | all instances written with zero | every writable field reads 0 | TB R | one APB read each | a bit cannot be cleared
  DRS-INJ | REQ-IF-008 | irq_inj written with all causes, irq_en 0 | irq_raw holds every cause and irq_sts reads 0; the interrupt output stays low | TB P, R, XP | 400 polls | a cause is missing or masked causes show
  DRS-EN | REQ-IF-008 | irq_en all ones | irq_sts equals irq_raw and the interrupt output is high | TB R, WP | 400 CLK-PHY | enable has no effect
  DRS-W1C | REQ-IF-008 | irq_raw written with ones | irq_raw reads 0 and the interrupt output is low | TB P, WP | 400 polls | a flag cannot be cleared
Expected outcome: every instance behaves as the CSR description says.
Defect/fault targeted: wrong bank decode, truncated field, aliasing of instances, stuck interrupt bit.
Checker/oracle: field positions and types of spec/csr/regs_usb2.json; harness R, P, XP, WP.
Reproducibility: python env/scripts/regress.py full t_dir_reg_sweep (seed 1 of testlist.csv).
Waveform: N/A: outside the ten priority tests of R-283.
Evidence: runs of t_dir_reg_sweep in sim/index.csv.
AI-generated candidate (R-117).
"""
import sys

from usb2lib import *

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
cfg = sys.argv[2] if len(sys.argv) > 2 else 'ep'
NEP = {'ep': 16, 'hc': 0, 'dma': 5}[cfg]                 # endpoint instances: NUM_EP + 1
NHC = {'ep': 0, 'hc': 16, 'dma': 0}[cfg]
NCH = {'ep': 0, 'hc': 0, 'dma': 16}[cfg]
s = Scn('dir_reg_sweep_%s' % cfg, seed=seed)
SKIP = {'ctrl', 'hport', 'phy_acc', 'irq_inj', 'irq_raw', 'irq_en', 'fifo_ctl', 'lpbk_sts', 'dctrl'}
DATA_RWI = ('_xfr', '_xfer', '_dma')                      # registers whose rwi fields are plain data until a channel is enabled


def instances(name):
    if name.startswith(('epi_', 'epo_')):
        return NEP
    if name.startswith('hc_') and name != 'hc_sum':
        return NHC
    if name == 'dma_map':
        return NCH
    return 1


regs = []
for reg in REGS:
    name = reg['name'][3:]
    if name in SKIP:
        continue
    wr = res = 0
    for f in reg['fields']:
        hi, lo = bits(f['bits'])
        w = ((1 << (hi - lo + 1)) - 1) << lo
        if f['name'] == 'reserved':
            res |= w
        elif f['type'] == 'rw' or (f['type'] == 'rwi' and name.endswith(DATA_RWI)):
            wr |= w
    n = instances(name)
    if wr and n:
        for i in range(n):
            regs.append((int(reg['offset'], 16) + 4 * i, wr, res, i))

s.chk('DRS-ONES')
for k, (a, wr, res, i) in enumerate(regs):
    s.emit('W', a, wr)
s.emit('IB', 200)
for a, wr, res, i in regs:
    s.emit('R', a, wr, wr | res)
for cid, pats in (('DRS-ALT', (0xAAAAAAAA, 0x55555555, None)), ('DRS-ZERO', (0,))):
    for pat in pats:
        vals = []
        for k, (a, wr, res, i) in enumerate(regs):
            v = s.rng.getrandbits(32) if pat is None else (pat ^ ((k * 0x01010101) & 0xFFFFFFFF) if pat else 0)
            vals.append(v & wr)
            s.emit('W', a, v & wr)
        s.emit('IB', 200)
        s.chk(cid)
        for (a, wr, res, i), v in zip(regs, vals):
            s.emit('R', a, v, wr | res)

ALL = 0x01FFFFFF
RAW, EN, INJ, STS = (addr(n) for n in ('irq_raw', 'irq_en', 'irq_inj', 'irq_sts'))
for rnd in range(2):
    s.emit('W', RAW, ALL)
    s.emit('IB', 40)
    s.emit('W', EN, 0)
    s.emit('W', INJ, 0)
    s.emit('IB', 40)
    s.emit('W', INJ, ALL)
    s.chk('DRS-INJ')
    s.emit('P', RAW, ALL, ALL, 400)
    s.emit('R', STS, 0, ALL)
    s.emit('XP', 1, 0, 1)
    s.emit('W', EN, ALL)
    s.emit('IB', 40)
    s.chk('DRS-EN')
    s.emit('R', STS, ALL, ALL)
    s.emit('WP', 1, 1, 1, 400)
    s.emit('W', INJ, 0)
    s.emit('W', RAW, ALL)
    s.chk('DRS-W1C')
    s.emit('P', RAW, 0, ALL, 400)
    s.emit('WP', 1, 0, 1, 400)
    s.emit('W', EN, 0)
print(s.save('ops/dir_reg_sweep_%s_s%d.ops' % (cfg, seed)))
