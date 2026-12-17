
- HDR-2026-11-25 (testcase headers, R-281 and R-286; done on the user's request "viết header R-281/R-286 cho các generator"). Every
  generator of tests/usb20/testlist.csv now starts with the template header (test ID, priority, purpose, requirements, configuration,
  software flow, stimulus, checkpoint table, expected outcome, defect targeted, oracle, replay command, waveform, evidence); the five
  configuration-sweep tests (t_dev_pipe_equiv, t_dev_ulpi_traffic, t_dir_timing_ts1, t_host_ulpi_ocp, t_ulpi_axis) have their header
  in tests/usb20/tc_<test>.txt; the shared bring-up checkpoints (DBR-*, DBU-*, HBU-*) are catalogued in usb2lib.py, devlib.py and
  hostlib.py. Each checkpoint ID is executable: the generator emits op `CHK <id>` before the checks that belong to it; the harness logs
  `CHKPT @t: <id>` and `CHKPT_END <id> checks=<n>` and fails the run when a checkpoint executed no check (negative control r3900,
  tests/ops/nc_chk_empty.ops: FAIL "checkpoint EMPTY executed no check", as intended). env/scripts/header_check.py checks the headers
  and the regenerated operation files of every testlist row and seed (H1 fields, H2 at least five documented IDs, H3 listed = emitted,
  H4 every CHK followed by a check, H5 at least five distinct checkpoints per test): 49 of 49 tests pass. ops_audit.py now counts XK,
  TC and WS as checks (they were missing from its list). The operation files changed only by the CHK lines (zero-time), so every
  build was rebuilt and the regression must be rerun for run-bound evidence.
  Claims of the old prose docstrings that no check backs (found while writing the headers; now listed under "Known gaps" in the
  headers and no longer claimed): t_fi_ram_parity (data after the faulty read is FLUSHed unchecked; OUT memory after the faulty drain
  not compared); t_host_babble (ch_halt and the memory behind the babble buffers not compared); t_dev_axis_udf (XP with mask 0 checks
  nothing; fifo_udf/unf only printed); t_host_conn (return to the full-speed idle row and the low-speed reset length not checked);
  t_dev_edge (len error flags only printed; acceptance of the earliest ACK not checked); t_dir_test_mode (J/K stream bytes not
  compared); t_dir_loopback (the "frozen after exit" claim is not shown by a saturated counter); t_host_periodic (only the first poll
  interval measured); t_fi_ulpi_abort (truncated packet FLUSHed; M09 survives); t_dev_ulpi_traffic (M08 survives). None of these turned
  a failing behavior into a PASS that a check reported; they are untested claims. The requirement ID REQ-PERF-002 that the agent first
  wrote into the pipe header does not exist in the specification; it was replaced by DEC-003 and DEC-029 before any run.
- LOG-CLEANUP-2026-11-25 (on the user's instruction "xóa hẳn mọi log, giữ lại test vectors và waveform"): all 2003 files *.log under
  verification/sim were deleted permanently (sim.log of every run, build.log of every build, formal and parameter-build logs, the
  regress/rebuild/mutate/oracle/priority-wave logs). Kept: every wave.vcd (23), the test vectors (in__*.ops of each run and tests/ops),
  bins.txt, run_record.json, resource_usage.json, build records, sim/index.csv and the generated reports. Consequence: the CHKPT and
  RESULT lines can no longer be re-read; testcase_review.py, make_report.py and update_vplan.py give wrong numbers until the regression
  is rerun (python env/scripts/regress.py full, then run_builds.py).
- BUG-050 (fixed, RTL, DEC-048; found 2026-11-25 by checking the PHY rows against ULPI 1.1 Table 40 during the TUSB1210
  integration review, plan review/USB20_REVIEW_ALL.md chapter C1 approved by the user): five states of `m_usb2_spd` drove a
  combination of XcvrSelect / TermSelect / OpMode / pull-downs that a PHY does not ensure. PHY-01 host port reset 01/1/11 (OpMode 11b
  is optional and not implemented by TUSB1210, USB3320, USB3500; with no transmit the line stays J, so no device would be reset on
  such a PHY) -> 00/0/00 (SE0 from the high-speed terminations); PARA_USB2_RST_OPMODE removed. PHY-02 host suspend of a high-speed
  port 00/0/00 -> 01/1/00. PHY-03 host resume of a high-speed port 00/0/10 -> 01/1/10. PHY-04 device suspend and L1 after high
  speed 00/0/00 (D+ pull-up removed: the hub would see a disconnect; this also violated the spec row of section 6.3) -> 01/1/00.
  PHY-05 soft-disconnected device 01/0/00 without pull-downs -> non-driving 01 (also the reset value of the registered mode
  outputs: in the PIPE_MODE build a soft reset showed 01/0/00 for 7 cycles, caught by a_phy_row in run r4183). PHY-06 new CSR field
  u2_hport.ext_vbus: ULPI OTG Control DrvVbusExternal = DrvVbus AND ext_vbus (TUSB1210 CPEN). Mutants M28 to M33.
- FND-016 (oracle weakness behind BUG-050, same class as INTEGRITY_HOLD): the PHY models of the harness did not derive the line state
  from the termination rows, so the scenarios forced the line themselves: host_bringup checked OpMode 11b on the pins and then drove
  SE0 by `LS 0`; the device suspend checks masked every mode pin except SuspendM; the host suspend and resume had no mode-pin check;
  t_host_conn (ls) kept the low-speed idle on the line during the whole reset. Every host test passed although the reset row could
  not produce SE0 on a real PHY. Corrective action: assertion a_phy_row in every run (defined rows of Table 40, only suspend rows
  while SuspendM is low); op LSR: the line follows the row (SE0 only under the host high-speed terminations, otherwise the idle state
  of the attached device) until the scenario takes the line back with LS; ULPI PHY model rejects OpMode 11b (bus rule 7); full-mask
  row checks in the host reset, suspend, resume and device suspend, L1 and soft-disconnect steps; new checkpoints DBU-OFF,
  HCN-LSRST (also closes the old gap "low-speed reset length not measured"), FOC-EXTVBUS. A first form of LSR set the line once and
  made t_host_conn (ls) fail at the end of the reset (r4129); LSR became continuous. CORRECTION 2026-11-26: the r4129 failure was
  wrongly attributed to the model and the test was not rerun after the model change; full regression r4312 failed the same way
  (identical four checks), and the cause is the RTL defect BUG-051 below.
- BUG-051 (fixed 2026-11-26, RTL, introduced by BUG-050 PHY-01; found by t_host_conn (ls), runs r4129 and r4312): at the end of a
  host port reset without the high-speed handshake, `m_usb2_spd` set the port speed again from the line state (K idle = low
  speed). With the PHY-01 reset row 00/0/00 the line is SE0 until the reset ends, so a low-speed device became a full-speed port
  (hsts.port_speed 1, full-speed row 01/1/00 instead of the low-speed row 10/1/00). Before BUG-050 the low-speed reset row let the
  line show the low-speed idle, which hid the dependency. Fix: keep the low-speed result of the connect, otherwise full speed
  (a failed chirp falls back to full speed as before). Checkpoints HCN-LSRST, HCN-LSENUM, HCN-LSROW detect it.
- Results after BUG-050 and BUG-051 (2026-11-26): rebuild of all 21 builds PASS (docs/verification_report.md section 20.5); full regression
  docs/verification_report.md section 20.5 189 runs, 188 PASS, 1 GENERATOR FAILED (t_rand_dev16_traffic seed 2, OSError Errno 22 while writing the
  .ops file; environment, rerun r4566-r4568 PASS, docs/verification_report.md section 20.5). The same Errno 22 hit t_fi_axi_err and
  t_dev_ulpi_traffic in docs/verification_report.md section 20.5; it moves between tests and is not caused by the RTL (cause not found; a transient
  lock of the file on Windows is suspected). Mutants M28 to M34 all KILLED by the intended check (docs/verification_report.md section 20.5,
  r4569-r4575): M28, M29, M31, M32 by a_phy_row; M30, M33, M34 by scenario checkpoints. header_check 50/50; testcase review
  effective 37, weak 12, not_run 1 (t_dir_clkstop, FND-015, unchanged).
- ENV-2026-11-26 (environment, not RTL): Errno 22 at the .ops write. All generators write through usb2lib.Seq.save; it now
  retries the open up to 6 times (0.5 s steps) and reports each retry on stderr. Generated content is unchanged (host_conn_ls_s1
  and dev_enum_bulk_dma compared byte for byte with the run inputs of r4500 and r4577); header_check 50/50. The root cause (which
  process holds the file) is not identified.
- BUG-052 (fixed 2026-11-26, RTL, DEC-049; was FND-015 from review F-005, runs r2108 and r2109): a UTMI+ build could not leave
  suspend when the PHY stopped CLK-PHY (UTMI 1.05 p. 21 and p. 48 allow it and require the link to negate SuspendM without the
  clock): every wake decision was in m_usb2_spd (CLK-PHY). Fix (plan review/USB20_REVIEW_ALL.md chapter C2, option B,
  answers Q1-Q4 recommended): new always-on m_usb2_utmilp in CLK-BUS (CDC-008, EXC-006, SVA-017); o_utmi_suspend_n = engine
  request OR wake request. Found while planning: G-1 a suspended host port ignored the line (remote-wake K lost, disconnect not
  reported) -> HP_SUSP exits on the K of the port speed and on SE0 after a 4 ms reversion window; G-2 device chirp 1.6 ms could
  end after TUCHEND (7.0 ms) with a PHY that starts its clock in 5.6 ms -> 1.2 ms. Two design points found during the RTL work:
  on a low-speed port the K is LineState 01b (J and K swap), and a high-speed device shows SE0 for up to 3 ms after the port
  suspends, so the detector never stores SE0 as the idle value and the host ignores SE0 during the window. Harness: t_dir_clkstop
  waited in CLK-PHY cycles while the clock was stopped (it could never pass); waits during clock stop now count CLK-BUS cycles
  (op IB); new ops PCLKD (PHY clock start delay) and XWAKE (SVA-017 activity); five scenarios dev, devrst, host, hostrw,
  hostdisc moved from the open tier to nightly; mutants M35 to M39.
- BUG-053 (fixed 2026-11-26, RTL, found by t_dir_clkstop host, hostrw, hostdisc, runs r4593-r4595): the speed engine dropped
  SuspendM in the first cycle of DV_SUSP / HP_SUSP. Status words and events reach CLK-BUS through the m_usb2_xreg scanner (one
  slot per cycle, up to 169 slots), so with a PHY that stops CLK-PHY 8 cycles after SuspendM falls hsts.port_susp_sts stayed 0
  for the whole suspend (poll failed after 3000 reads; the port itself was suspended and resumed correctly). The same applies to
  sts.suspended, the suspend interrupt and the ULPI low power entry. Fix: m_usb2_xreg output o_upd_busy (published word not yet
  pushed, pending event set or command clear, output stage full) through m_usb2_regs to m_usb2_spd; SuspendM falls only after 8
  quiet cycles in suspend (reg_sq). Not caught before because no scenario stopped the PHY clock and then read the status. A first form also raised SuspendM again whenever the crossing became busy during suspend (LineState is a published field):
  on a disconnect the SE0 raised SuspendM, the wake detector disarmed and could not re-arm on SE0, and the disconnect was never
  reported (hostdisc r4603); only the first fall of a suspend period waits now.
- FND-017 (checker weakness, fixed 2026-11-26): check_cdc_struct.py read the name of every port declared with a width as the type
  keyword ('logic'), so vector connections were never classified (26 of 99 ports of m_usb2_regs, 64 of 134 wires). Fixed parser;
  m_usb2_regs gets per-port domains (*_ph_* and o_xreg_busy on CLK-PHY). Result after the fix: 0 violations on 134 wires.
- Results after DEC-049 (2026-11-26): rebuild of all builds PASS; full regression docs/verification_report.md section 20.5 194 runs, 0 not passing
  (t_dir_clkstop 5 scenarios in the nightly tier, no longer open); parameter builds 0 FAIL (docs/verification_report.md section 20.5). Mutants M35 to
  M40 (docs/verification_report.md section 20.5): M35, M37 to M40 killed; M36 (no glitch filter) first SURVIVED because XWAKE checked 'at least
  0 wakes' and could not fail; XWAKE now checks the exact wake count and M36 is killed (r4819). header_check 50/50; testcase review
  effective 38, weak 12; report 187 of 188 rows pass (the one open row is the AI review record r0647). Priority waveforms: only
  tests 1 to 4 were regenerated (r4820 to r4823); tests 5 to 10 stopped at the disk guard R-279 (free disk 1.9 GB, limit 2.0 GB),
  so sim/waveform_index.csv still holds the pre-DEC-049 waveforms (r4576 to r4585) for those six.
- Open (2026-11-26): the host_port state diagram (spec/figures/usb2_fsm_host_port.drawio and .svg) was not redrawn for DEC-049; the layout check of the
  tool failed with crossings (36 arrows on 11 states), the old picture is kept and the spec figure caption says so; the JSON and the state table are current.
- CSR regeneration note (2026-11-25): the CSR generator repository moved to a5ec92e, whose rwi write priority differs from the
  delivered CSR (generated with a8fb7d4 plus a local VLSIT_SYNTHESIS guard). The new field was generated with a8fb7d4 and
  spec/csr/csr_guard.py; with the old workbook this flow reproduces the delivered file byte for byte, and the new file differs only
  by u2_hport.ext_vbus. The workbook tool `fill` drops row 9 "Register Event Sideband"; it was restored by hand.
- BUG-054 (fixed 2026-12-09, RTL, DEC-050; found 2026-12-08, found by t_dir_xfr_count r0640, reduced to t_dir_abort_tx): the transmit fill of m_usb2_dma ends a job
  only when xsize is used up (or on a window error). ep_dis of an IN endpoint, a halted OUT channel and a transmit flush do not end it,
  so a transfer larger than its FIFO region that software aborts keeps the shared transmit DMA. Device (run r0643): after ep_dis and
  flush, endpoint 2 only answers NAK and endpoint 1 armed again sends stale data. Host (run r0647): after STALL and flush, OUT channel 1
  sends data of the aborted transfer on the bus and the device acknowledges it. Control cases that fit the region pass (r0642, r0646).
  Only AXI master builds have this DMA. FIXED by DEC-050 (all four steps approved by the user 2026-12-09; one job per endpoint and channel, a job ends on ep_dis, ch_dis, halt, core_en falling and flush). Test t_dma_abort (TEST-040), runs r0965-r0968 PASS. A human has not reviewed the cause or the fix.
- BUG-055 (fixed 2026-12-09, RTL, DEC-050; found while analyzing BUG-054): the transmit fill of m_usb2_dma serves one transfer until it is used up
  and waits in T_CRED for room of that one region. Without any abort, an IN transfer larger than its region that the host does not read
  makes every other IN endpoint answer NAK, EP0 included (probes hol, ep0), and a rarely polled interrupt OUT channel stops a bulk OUT
  channel of the host (probe hhol). Repro: review/2026-12-09_dma_repro. FIXED by DEC-050 (per-endpoint jobs, one packet per grant, endpoint 0 first); test t_dma_abort (TEST-040) PASS r0965-r0968. A human has not reviewed it.
- BUG-056 (fixed 2026-12-09, RTL, DEC-050): a transmit job that is still waiting for the DMA is not removed by ep_dis (reg_job_i, reg_job_h). It
  is filled later, after the flush, and the endpoint then sends the data of the withdrawn transfer (probe pend). Repro:
  review/2026-12-09_dma_repro. FIXED by DEC-050 (a waiting job ends with ep_dis); test t_dma_abort (TEST-040) PASS.
- BUG-057 (fixed 2026-12-09, RTL and specification, DEC-051): the host sends the OUT channel with the lowest index of a class, but the shared queue
  holds the data in the order the DMA filled it. A channel armed behind a higher numbered one sends that channel's data to its own
  endpoint (probe horder). DEC-008 asks software to arm in channel order, which a driver that resubmits transfers cannot keep, and
  nothing reports the violation. Repro: review/2026-12-09_dma_repro. FIXED by DEC-051 (the user asked for a parameter option and a sizing formula: PARA_USB2_HOST_CHQ_EN, PARA_USB2_HOST_CHQ_WORDS, section 10.4); test t_host_chq (TEST-043), runs r0971-r0974 PASS.
- BUG-058 (fixed 2026-12-09, RTL, DEC-052): in the AXI master builds the done flag of a received transfer is raised by the packet engine in CLK-PHY
  while the DMA is still writing the data: at the first read of done 367 of 512 bytes are missing (probe rx). Existing tests wait before
  they check memory and do not see it. Repro: review/2026-12-09_dma_repro. FIXED by DEC-052 (rx_idle and tx_idle status bits and interrupt causes, as the user asked); test t_dma_idle (TEST-041), runs r0963-r0964 PASS.
- BUG-059 (fixed 2026-12-09, RTL, DEC-050): m_usb2_axs has no flush input, so the transmit credit of a region is not restored when software flushes
  it; after a flush of a full region o_dma_req of its write window never rises again until core_en = 0 (probe axs). Repro:
  review/2026-12-09_dma_repro. FIXED by DEC-050 (the flush returns through the bus port and the event FLUSHED gives the credit back); tests t_dma_abort (TEST-040) and t_axs_coreoff (TEST-044, r0975) PASS.
- BUG-060 (fixed 2026-12-09, DEC-050; found 2026-12-09): AXI slave builds, host role: the request of a write window of a host region (30, 31) is computed from `region[3:0] + 1`, a queue that does not exist, so `o_dma_req` does not follow the host queue (probe `probe_axshost.py bug`: region 31 with size 0 still requests). No build of the matrix had the host role with AXI slave windows. RTL `m_usb2_axs.sv` `p_com_cond`. Fixed with the host queue request; checked by the build configurations of REQ-PARAM-005 (run_builds r0832 PASS) and t_host_chq with AXI-slave windows (TEST-043).
- BUG-061 (fixed 2026-12-09, DEC-050 item 6; found 2026-12-09 by reading): writing `u2_hc_ctrl.ch_dis` does not raise `u2_hc_int.ch_halt`, although the CSR description says that hardware clears the bit and raises ch_halt. No test used ch_dis. RTL `m_usb2_host.sv` `o_hc_int_set` bit 1. Fixed: ch_dis raises ch_halt when no transaction of the channel runs; test t_host_chdis (TEST-042), runs r0969-r0970 PASS.
- BUG-062 (fixed 2026-12-09, DEC-050 item 7; found 2026-12-09 by t_dma_abort checkpoint DABT-CORE): clearing `u2_ctrl.core_en` does not empty the transmit queues in CLK-PHY while the DMA and the write windows restore their credit to the full size; after the core is enabled again an IN endpoint sends the data queued before. Present in the baseline RTL (probes `probe_coreoff.py bug`, `probe_axs_coreoff.py bug`). Fixed: the falling edge of core_en flushes every transmit queue that holds data, in the DMA and in the write windows. Tests t_dma_abort (TEST-040) and t_axs_coreoff (TEST-044, r0975) PASS.
- BUG-063 (fixed 2026-12-09, DEC-053; found 2026-12-09 while analyzing BUG-062): `u2_ctrl.swrst` resets only the CLK-PHY side of the three FIFOs of m_usb2_cdc_fifo, so their Gray pointers disagree afterwards. After any traffic, every later IN transfer sends wrong data and received packets reach memory wrong (probe `probe_swrst.py bug`; t_swrst on the baseline RTL). The existing soft-reset checks did not move data after the reset. Present in the baseline RTL. Fixed by DEC-053 (both sides of the FIFOs are reset after the data interface is quiet; ports `i_soft_act`, `o_quiet`, `o_soft_phy` of `m_usb2_rst`); test t_swrst (TEST-045), runs r0976-r0981 PASS. Residual limit: a hung AXI memory or manager keeps rstbusy at 1, and a burst of an AXI slave window in progress ends with SLVERR.
- BUG-064 (fixed 2026-12-09, RTL, DEC-054, ULPI builds; found by t_dev_ulpi_traffic r0931 at DSL-SWRST): `m_usb2_phyif_ulpi` is reset by `u2_ctrl.swrst` (`w_rst_n_core`) while it owns a transaction on the bus of a PHY that is not reset. By the reset moment: a register write before the data byte leaves 00h in Function Control (SuspendM 0) and the PHY waiting for STP; after the data byte the STP is lost and the interface hangs; during a transmit the PHY keeps sending 00h bytes and takes the next register write as packet data; in low power the link forgets that the PHY sleeps and writes without a wake. Present in the baseline RTL (probe `probe_ulpi_swrst.py`, cases fc, tx, lp). The BUG-063 change moved the soft reset one CLK-BUS cycle later, which moved the back-to-back writes of the test (core_en 0, then swrst) into the window. FIXED by DEC-054, option A chosen by the user on 2026-12-09: the adapter is reset by the hard reset only, a soft reset wakes a sleeping PHY and the adapter writes both mode registers again, and no register operation starts while the PHY sleeps (`i_soft_phy`, `w_lp_hold`, `w_resync_go` in `m_usb2_phyif_ulpi.sv`). Evidence: probe sweep `probe_ulpi_swrst.py` 30 of 30 PASS (cases fc, tx, acc, lp) and runs r1020-r1029 of sim/index.csv (`t_dev_ulpi_traffic` 6, `t_ulpi_swrst` 4, TEST-046) PASS; before the fix r0931 FAILED. Not verified: the full regression, the host role, a PHY that stops its clock in low power (the PHY model keeps its clock), and the behavior of a real PHY (the hang is inferred from the PHY model). A human has not reviewed the cause or the fix.
- STATUS-2026-12-09 (state of the evidence for BUG-054 to BUG-064): the first full regression (r0771 onward, RTL before BUG-064) had 224 runs: 148 PASS, 1 FAIL (r0931, BUG-064), 75 not run because the free disk fell below 2 GB (R-279). After the BUG-064 fix only the runs named above were repeated. The full regression, coverage, mutation and the report (docs/verification_report.md, docs/dv_spec.md) were NOT redone on the final RTL; the coverage figures in the report belong to older RTL. The vplan, the testcase review and the report are generated from run results and still lack the tests t_dma_idle, t_dma_abort, t_host_chdis, t_host_chq, t_axs_coreoff, t_swrst and t_ulpi_swrst. BUG-063 and BUG-064 residual limits are listed in their entries. The leftover probe operation files in tests/ops (ulpirst_*, hol_*, ep0_*, pend_*, hhol_*, horder_*, rxdone_*, axsfl_*, axshost_*, chdis_*, coreoff_*, axscoff_*, swrst_ctrl, swrst_bug) are not part of any test.
- BUG-065 (fixed 2026-12-17, RTL, DEC-055, UTMI+ builds; found by the formal report of 2026-12-16, PRP-RX-ILL-01): `m_usb2_lnkrx` took the first byte with RXValid = 1 as the PID even when RXActive was 0, so a stray byte from a non-compliant PHY started a packet, and the next real packet was lost or failed its CRC. FIXED (decision D1): bytes with RXValid = 1 and RXActive = 0 are ignored and each pulses `o_err_pid` (`u2_irq_raw.pid_err`); new `w_stray`/`reg_s_stray` in `m_usb2_lnkrx.sv`. The ULPI adapter never gives RXValid without RXActive, so it is not affected. New harness op STRAY and test `t_rx_stray` (TEST-047): r1034 PASS on the fixed RTL; r1038 FAILED on the RTL before the change (no ACK, crc_err, memory wrong). r1032 (FAIL, pid_err read before the CDC latency) and r1033 are debug runs; r1035 and r1037 are labelled base_* but ran the fixed RTL (wrong exclude) and are not evidence. Final-RTL runs: see STATUS-2026-12-17. A human has not reviewed the cause or the fix.
- BUG-066 (fixed 2026-12-17, RTL, DEC-056, ERR-018, AXI-master builds; formal PRP-DMA-04, DMA-06, SymbiYosys trace of PRP-SG-02): an IN endpoint or OUT channel armed with `mps` = 0 and `xsize` > 0 made packets of 0 rows, so ARLEN = 0xFF (a 256-beat read across 4 KB without FIFO credit), and the window check passed a buffer starting at `wlim` + 1. FIXED in `m_usb2_dma.sv`: `mps` = 0 with bytes left ends the job in T_CRED before any AXI access with `dma_err` (`w_t_cfg_bad`); a transmit descriptor with `len` = 0 ends the transfer without a buffer read; the window check also rejects a start above `wlim`. Not changed: the USB engine answers an IN token to the `mps` = 0 endpoint with a zero-length DATA0, so software must disable the endpoint. Test `t_dma_mps0` (TEST-048): r1036 PASS on the fixed RTL; r1039 FAILED before the change (a_axim burst longer than 16 beats, a_axim_win read at 0x10000). A human has not reviewed the cause or the fix.
- BUG-067 (fixed 2026-12-17, RTL, DEC-057, AXI-master builds; formal PRP-DMA-10, DMA-13): AWLEN, AWCACHE, AWPROT, ARLEN, ARCACHE and ARPROT came straight from `u2_dma_cfg`, so a write of the register while an address waited for READY changed the address phase in flight (AXI protocol error). The specification contradicted itself on when `u2_dma_cfg` and `dma_en` may change. FIXED (decisions D2, D3 option b): `reg_aw_cfg` and `reg_ar_cfg` copy `u2_dma_cfg[11:0]` except while AxVALID = 1 and AxREADY = 0, and drive the burst length and attributes; `dma_en` may be cleared at any time; `u2_dma_cfg` may be written at any time. Harness: new op AXH (hold AWREADY or ARREADY) and an `a_axim` check that AxLEN, AxCACHE and AxPROT are stable before READY (only the address was checked before). Test `t_dma_cfg_live` (TEST-049): r1083 PASS (32-bit AXI) and r1090 PASS (64-bit) on the final RTL; r1041 and r1093 FAILED on the RTL before the change (six a_axim stability errors). A human has not reviewed the cause or the fix.
- BUG-068 (fixed 2026-12-17, RTL, DEC-058, AXI-master builds; formal PRP-SG-03, SG-02): the window check of REQ-IF-014 used the byte length of a packet, but bursts cover whole beats, so a legal 13-byte IN transfer read up to 3 bytes (7 on 64-bit AXI) above `u2_dma_wlim`, and a receive burst addressed bytes above it with WSTRB = 0. FIXED (decision D4 option b): the receive buffer, the receive descriptor buffer and the transmit buffer lengths are rounded up to whole beats in the check (`w_r_len_up`, `w_d_len_up`, `w_t_len_up`). Also H5 (D5): a received packet whose tag is not below `PARA_USB2_NHC` (host) or `PARA_USB2_NEP1` (device) is dropped with `dma_err` (ERR-019, DEC-059); not reachable by a compliant sequence, so no simulation test, left to the formal target `dma`. Test `t_dma_win_row` (TEST-050): r1084 PASS (32-bit) and r1091 PASS (64-bit) on the final RTL; r1043 and r1094 FAILED before the change (a_axim_win write and read bursts outside the window). Spot checks on the final RTL: r1085 t_dma_mps0, r1086 t_rx_stray, r1087 t_fi_axi_err, r1088 t_dma_abort, r1089 t_dma_idle_dev, r1092 t_rx_stray (w16) PASS. A human has not reviewed the cause or the fix.
- STATUS-2026-12-17 (state of the evidence for BUG-065 to BUG-068): all 24 builds were rebuilt from the final RTL and harness (rebuild_all.py), then the nightly tier ran as r1095 to r1268: 174 PASS, 0 FAIL, 13 runs of six tests not run because the free disk fell below 2 GB during the run (R-279). Those six tests (t_dev_iso_int_mix, t_dev_sg_dma, t_dev_suspend_lpm_reset, t_dir_test_mode, t_fi_axi_err, t_fi_xq_full) were run again as r1269 to r1284: 16 PASS. So every nightly run passes on the final RTL, including the new tests t_rx_stray (r1261 to r1263), t_dma_mps0 (r1264), t_dma_cfg_live (r1265, r1266) and t_dma_win_row (r1267, r1268). An earlier nightly run on the BUG-065/066 RTL was stopped after 34 runs with no failure, because it did not include BUG-067/068. NOT done: the full tier, coverage, mutation and the report (docs/verification_report.md, docs/dv_spec.md); the formal re-runs of the 2026-12-16 properties (q3aformal, DV owner; target dma with and without the role-stability assumption for DEC-059). The CSR workbook got a text-only edit (spec/csr/CSR_GENERATED.md); the generated CSR RTL is unchanged.
