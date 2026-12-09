# USB 2.0 controller: DMA, flush and completion defects, change plan

| Item | Value |
|---|---|
| Date | 2026-12-09 |
| Status | APPROVED 2026-12-09 (all four steps) with two changes, see section 11. Baseline RTL: HEAD `4738dde`. |
| Trigger | BUG-054 (abort of a long transmit transfer) |
| Result of the analysis | BUG-054 is one symptom; five more defects share its causes (BUG-055 to BUG-059) |
| Evidence | `review/2026-12-09_dma_repro/` (probes with control cases, `results.txt`), `verification/docs/bugs.md` |
| Author | AI agent; root causes are not confirmed by a human |

## 1. Defects

| Bug | What happens | Needs an abort? | Builds | Proof |
|---|---|---|---|---|
| BUG-054 | An aborted transfer larger than its region keeps the transmit DMA; other endpoints answer NAK, a host channel sends the aborted data | yes | AXI master | `t_dir_abort_tx` |
| BUG-055 | One IN endpoint that the host does not read blocks every other IN endpoint, **EP0 included**; a slow interrupt OUT channel blocks bulk OUT | **no** | AXI master | probes `hol`, `ep0`, `hhol` |
| BUG-056 | A job withdrawn while it waits is filled later; the endpoint sends the withdrawn data | yes | AXI master | probe `pend` |
| BUG-057 | A host channel sends the data of another channel to its own endpoint | no | AXI master (software rule DEC-008 broken) | probe `horder` |
| BUG-058 | The done flag of a received transfer is set before the data is in memory (367 of 512 bytes missing at the first read) | no | AXI master | probe `rx` |
| BUG-059 | After a flush of a full region the transmit request of the slave window never returns | flush | AXI slave | probe `axs` |

Each probe has a control case that passes on the same build, so the failure is not a scenario error.

## 2. Root causes

| Cause | Where | Explains |
|---|---|---|
| C1. The transmit fill is one run-to-completion job. `ENUM_ST_T_CRED` waits for room of that one region and never looks at another job; it leaves only when `reg_t_rem` is 0 or on a window error. | `m_usb2_dma.sv:724-779`, `:812-826` | 054, 055 |
| C2. Nothing tells the DMA that a transfer ended: `ep_dis`, `ch_dis`, a halt by STALL or errors, and flush do not touch `reg_job_*` or the running job. Channel halt is known only in CLK-PHY (`m_usb2_host.sv` `w_halt_hit`). | `m_usb2_dma.sv:628`, `:810-826` | 054, 056 |
| C3. A host class has one shared queue without an owner. The DMA fills it in its own order; the host engine reads it for the lowest numbered active channel (`w_head_np`, `w_head_p`). | `m_usb2_host.sv:330-355`, DEC-008 | 057, host part of 054 |
| C4. Flush and data travel on different crossings: flush through the register command FIFO, rows and credit through `m_usb2_cdc_fifo`. The DMA restores credit at the register write, before the FIFO manager flushed; `m_usb2_axs` has no flush input at all. | `m_usb2_dma.sv:628`, `m_usb2_axs.sv:480-488`, `m_usb2_core.sv` `w_fl_tx` | 059, a credit race |
| C5. Completion is decided in CLK-PHY when the packet enters the FIFO, while the memory write happens later in CLK-BUS. Software has no other sign that the DMA is finished with a buffer. | `m_usb2_dev.sv` `w_o_done_hit`, `m_usb2_dma.sv:506` | 058 |

Why a patch of BUG-054 alone is not enough: ending the job on `ep_dis` removes the abort case only. BUG-055 needs no abort at all, and a driver
that never aborts still hits it.

## 3. Proposed design

### 3.1 Transmit DMA: one packet per grant, a job per endpoint or channel (C1)

- A job table with one slot per endpoint (device) or channel (host): `live` and `rem[18:0]`. The buffer address and the descriptor pointer
  are already written back to the CSR after every packet, so they need no copy.
- The engine moves **one packet**, writes back, then selects the next slot: EP0 first, then round robin. A slot is eligible only when its
  queue has room for its next packet, so a full region is skipped instead of waited for.
- The selection scans one slot per clock (at most 16 clocks), which avoids 16 parallel comparators.

### 3.2 Cancel (C2)

| Source | Where seen | Action |
|---|---|---|
| `ep_dis`, `ch_dis` written | CLK-BUS, at once | clear the slot |
| Hardware halt of a channel (STALL, three errors, babble) | CLK-PHY, sent as a new STOP event in the existing event FIFO (event type 2 of 4 is free) | clear the slot |
| `dma_en` = 0 or `core_en` = 0 | CLK-BUS | clear all slots |

The cancel takes effect **at a packet boundary**. A packet that has started is finished and committed: no AXI request is withdrawn, every read
beat is taken, and no half packet stays in a queue. The delay is at most one packet.

### 3.3 Flush ordered with the data (C4)

1. Software writes `fl_tx` as today.
2. The bus side (DMA, or `m_usb2_axs` in slave builds) cancels the owner of that queue, finishes the packet or burst in progress and sends the
   existing request `OP_FLUSH` **through the request FIFO**, behind all its rows.
3. The FIFO manager flushes and returns a new FLUSHED event (type 3), behind all older credit events.
4. Only then the bus side sets the credit to the region size and `fl_tx` reads 0.

Software rule, unchanged: flush after the endpoint or channel is disabled.

### 3.4 Host class queue with an owner (C3)

- The DMA fills a class queue for one channel at a time; another channel of that class may start only when the queue is empty again.
- The commit request carries the channel number; the FIFO manager keeps one owner per host queue; the host engine serves the owner instead of
  the lowest index. Zero-length packets and complete-splits need no data and keep today's rule.
- When the owner halts or is disabled, the DMA flushes that queue itself (3.3). Only the owner's data is in it, so nothing else is lost.
- AXI slave builds cannot know which channel software wrote for, so they keep DEC-008.

Remaining limit, stated openly: while the owner is held off by NAK, or a periodic owner waits for its interval, other OUT channels **of the same
class** wait. Software can free them with `ch_dis`. For the periodic queue the DMA queues only one packet at a time to shorten that wait.

### 3.5 Completion and release of buffers (C5)

- The packet event carries one more flag, "last packet of the transfer" (a spare bit of the event value).
- In AXI master builds with `dma_en` = 1 the done flag of an OUT endpoint or IN channel is set by the DMA after the **last write response** of
  that packet (after the descriptor write-back in scatter-gather mode).
- The `ep_dis` flag and `ch_halt` are set after the DMA has released the buffer: for transmit after the job is cancelled and the packet in
  progress has ended; for receive after the packets of that endpoint already in the receive ring have been written.
- Contract for software: **after done, ep_dis or ch_halt the DMA no longer reads or writes the buffer.**
- Slave builds are unchanged (software moves the data itself).

Found by reading, not reproduced: without 3.5 a packet of a disabled OUT endpoint is written to whatever address the register holds when the
DMA reaches it, so a reprogrammed buffer can receive old data.

## 4. Alternatives considered

| Topic | Alternative | For | Against | Choice |
|---|---|---|---|---|
| BUG-054 only | End the job on `ep_dis`, `ch_dis`, flush | small | leaves 055 to 059; halt by STALL is not covered | rejected |
| Transmit DMA | One DMA engine per queue | no arbitration | area and AXI arbitration grow with the endpoint count | rejected |
| Host queue | One queue per channel | removes the same-class wait | new CSRs for 16 regions, much more FIFO RAM (a 512 byte packet each), larger FIFO manager | offered as an option |
| Host queue | Drop the queued packet on NAK and fetch it again later | no new RAM | rewind of address, count and descriptor pointer; large change | not proposed |
| BUG-058 | Leave the flags, add a "DMA idle" status bit | smaller | every driver must poll it; the interrupt stays early | rejected |

## 5. Files and impact

| File | Change |
|---|---|
| `m_usb2_dma.sv` | job table, per-packet arbitration, cancel, ordered flush, host owner, done and release flags (largest change) |
| `m_usb2_fifo.sv` | STOP and FLUSHED events, owner registers of the two host queues, "last" flag in the packet event |
| `m_usb2_dev.sv`, `m_usb2_host.sv` | STOP request, "last" flag, no done set in DMA builds; host eligibility by owner |
| `m_usb2_axs.sv` | ordered flush and credit restore |
| `m_usb2_core.sv`, `m_usb2_regs.sv` or `m_usb2_xreg.sv` | wiring, flag sets from CLK-BUS, `fl_tx` clear |
| Specification and CSR text | section 10.5, DEC-006, DEC-008, descriptions of `done`, `ep_dis`, `ch_halt`, `fl_tx` |

No new register and no new top-level port. Estimated extra state: below about 600 flip-flops (estimate, not synthesized). Per packet a few
extra bus clocks for the selection; to be measured with `t_dev_perf`.

## 6. Order of work and proof

| Step | Content | Closes | Tests (each must fail before and pass after) |
|---|---|---|---|
| 1 | 3.1, 3.2 | 054, 055, 056 | probes `hol`, `ep0`, `hhol`, `pend`, `t_dir_abort_tx`; abort at random times, with and without scatter-gather |
| 2 | 3.3 | 059, credit race | probe `axs`; repeated disable and flush under traffic |
| 3 | 3.4 | 057 | probe `horder`; STALL of the owner with a second channel waiting |
| 4 | 3.5 | 058 | probe `rx`; disable of an OUT endpoint with data still in the ring |

Further proof: assertions (no new AXI read for a cancelled job; one owner per host queue; no done before the last write response); one mutant
per fix; slow and random AXI ready in the memory model (to be added if the harness has none); then the full regression, coverage, mutation and
report (about 5 to 6 hours of simulation).

The constant-bit toggle exclusion approved on 2026-12-09 is tied to the present list. A change of the RTL gives a new list, which needs a new
approval.

## 7. Why the tests did not find these

Traffic tests arm one transfer at a time or transfers that fit their region, so the DMA never waits. Receive tests wait 600 clocks after done
before they compare memory, including the tests added on 2026-12-08. No test disables, halts or flushes while another endpoint is active.

## 8. To be checked during the work (not analyzed to the end)

- Receive flush (`fl_rx`) clears the FIFO ring but not the packet event queue of the DMA or of the slave windows.
- Device bus reset and host disconnect do not deactivate armed transfers; the specification should say that software must disable them.

## 9. Until it is fixed (software workarounds, from code reading except where a probe is named)

| Bug | Workaround |
|---|---|
| 054, 055 | Keep every IN and host OUT transfer small enough to fit its region (control cases of the probes) |
| 056 | Do not disable an endpoint while another transmit transfer is still being fetched |
| 057 | Keep one OUT channel active per class |
| 058 | After done, wait until `u2_epo_dma` or `u2_hc_dma` has advanced past the received data before reading it |
| 059 | After flushing a window region, toggle `core_en` |

## 10. Decisions needed

1. Approve the plan: all four steps, or which ones.
2. Host OUT queue: owner of the shared queue (recommended) or one queue per channel.
3. Accept that done is set later in AXI master builds (after the memory write).

## 11. Approved design (2026-12-09) and progress

User decisions: all four steps; host OUT queue organisation is a **parameter option** with a parameter for the queue capacity and a
documented sizing formula; BUG-058 is solved with a **DMA idle status bit that is also a USB interrupt** (done is not delayed).

### 11.1 Differences from sections 3 and 5 (decided while detailing the design)

| Topic | Final design | Why |
|---|---|---|
| Host queue option | `PARA_USB2_HOST_CHQ_EN` 0: two class queues with an owner (sizes from `fifo_hnp`, `fifo_hpt`); 1: one queue per channel, channel n at `fifo_hnp.start + n * PARA_USB2_HOST_CHQ_WORDS`, size `PARA_USB2_HOST_CHQ_WORDS` words; `tx_sel` and slave `dma_map.region` = 10h + n. Needs NEP1 + NUM_HC <= 31 and NUM_HC * CHQ_WORDS <= FIFO_DEPTH | user decision; queue number is 5 bits; no new CSR |
| DMA idle | two status bits `u2_sts.rx_idle` [17], `tx_idle` [18] (short names: generator port name limit) and two causes `irq_raw` [25], [26] (set on busy-to-idle). RX idle: nothing received waits for memory (level of the receive ring from CLK-PHY, plus DMA receive engine). TX idle: engine idle and no job can start. Slave builds read 1, no event | one combined bit would stay busy for ever under traffic of the other direction |
| done, ep_dis, ch_halt | not delayed (no "last packet" flag). Software rule: after done / ep_dis / ch_halt wait for the idle bit (or the per-endpoint address register) before it touches the buffer | follows the idle-bit decision |
| Flush | the register path flush in CLK-PHY stays (it also frees a held-back slave write). The bus side blocks queue q from the rising edge of `fl_tx`, sends `OP_FLUSH` after `fl_tx` fell, and restores the credit on the new FLUSHED event (type 2). So the register path is always first | no change of the CSR clear path; no dead-lock on a held-back write |
| Halt of a channel | taken from the bus-side set pulse of `hc_int.ch_halt` in the register block; no STOP event | the crossing already exists |
| Host auto flush | on channel halt, or when hardware cleared `ch_dis`, the DMA flushes the queue holding that channel's data; the FIFO manager holds `OP_FLUSH` while the host engine is in an OUT transaction of that queue | the queue must not be emptied under a running transaction |
| `dma_en` = 0 | pauses at a packet boundary (does not cancel) | arming before `dma_en` is a legal sequence today |
| Periodic class queue | a channel with mc <= 1 queues one packet at a time | shortens the wait of other periodic channels |

### 11.2 Progress

- [ ] RTL: dma, fifo, host, axs, core, regs, cfgchk, tops; CSR JSON and regeneration
- [ ] rule check, lint
- [ ] probes fail before / pass after; new directed tests; per-channel build
- [ ] specification (DEC rows, sizing formula, software sequence)
- [ ] full regression, coverage, mutation, report; new constant-bit list (needs approval)

Found while detailing (to verify with a probe before the fix): in AXI slave builds `m_usb2_axs.p_com_cond` computes the request of a write
window from `region[3:0] + 1`, also for the host regions 30 and 31, so the request of a host OUT window watches a queue that does not exist.
