# Run report: implementation review of 023_USB20_Controller, 2026-12-17

Skill: vlsit-ip-impl-review (rule.md read in full; rule.md overrides SKILL.md, which overrides reference/).
Reviewer: Claude (AI). Six read-only subsystem reviewers worked in parallel (groups A to F), the lead reviewer
added the evidence layer (group G), merged, deduplicated and verified the Blocker claims, and an independent
second reviewer judged the audit sample.

## What was reviewed

| Input | Value |
|---|---|
| Specification | spec/VLSIT_USB20_CONTROLLER_HDS.md at commit b4e14d2 (83 requirements, 46 tests, 21 properties, 51 open items) |
| RTL | rtl/filelist.f at commit b4e14d2: 28 files, 20 751 lines, four tops |
| Verification | verification/docs (verification_report.md, bugs.md, plan_vplan.csv), verification/env, verification/tests/usb20 |
| Other evidence | lint/rtl_check_report.md, sdc/*.sdc, syn/*, cdc/ and rdc/ (empty), review/USB20_REVIEW_ALL.md, review/reference/2026-12-16_formal_fail_report.zip |

Baseline check: `hashes_before.txt` was taken at the start; its values equal `git show b4e14d2:<file>` with CRLF
line endings, so the reviewed baseline is exactly commit b4e14d2.

Changes made by another session during the review (not by this review): rtl/m_usb2_lnkrx.sv (BUG-065),
rtl/m_usb2_dma.sv (BUG-066) and spec/VLSIT_USB20_CONTROLLER_HDS.md (+7/-2 lines), under
review/2026-12-17_formal_fail_change_plan.md. Those two RTL files were read from b4e14d2; group F had cited two
lines of the edited m_usb2_dma.sv, which the build script maps back to the baseline (offset -13, checked by content).
The final hash check therefore differs for exactly these three files. This review modified no RTL, specification
or log; it wrote only review/REVIEW_USB20_IMPL.md, review/vlsit_impl_2026-12-17.md and this folder.

## Outputs

| File | Content |
|---|---|
| review/REVIEW_USB20_IMPL.md | bilingual report, 22 chapters, findings register (121 rows, all Pending) |
| review/vlsit_impl_2026-12-17.md | dated report: 95 review items, 58 potential bugs, 63 findings, fixes |
| matrix.csv | 83 rows, one per requirement |
| findings.json, scorecard.json, scorecard.md | report check output, weighted score 2.24, verdict Not ready |
| inventory.json, rtl_inventory.json, crosscheck.json, artifacts.json | spec facts, RTL inventory, static cross-check, artefact scan |
| agent_A..F.json, own_findings.json, items_pbs.json, vi_titles.json | raw and merged review data |
| gate_findings.json, gate.json, audit.json, audit_judged.json, grouped.json | gate input, metrics, audit sample and verdicts, root-cause groups |
| src/build_impl_review.py, src/content.py | the generator of all of the above (rerun with `python src/build_impl_review.py render`) |

## Script results

| Command | Result |
|---|---|
| vlsit_report_check.py REVIEW_USB20_IMPL.md --scorecard --matrix --inventory | RESULT: PASS (0 errors, 0 warnings); register 121 rows, 0 confirmed, 121 pending |
| vlsit_review_report.py check vlsit_impl_2026-12-17.md | RESULT: PASS (63 findings: fix 60, waive 2, none 1; 95 items, 56 issue; 58 potential bugs; 121 pending) |
| vlsit_scorecard.py scorecard.json | RESULT: PASS (weighted 2.24, verdict Not ready) |
| vlsit_review_gate.py metrics | RESULT: FAIL: 6 unwaived Critical (PB-02, PB-03, PB-22, PB-34, PB-36, PB-41); waivers 2/10; sampling 100 % traced by the group reviewers |
| vlsit_review_gate.py sample | 13 of 121 sampled (audit.json); independent second reviewer: 11 tp, 2 partial (F-003 gap numbers, PB-11 L1 is reported), 0 fp, 7 related misses noted (audit_judged.json) |
| vlsit_review_gate.py group | 121 findings in 43 root-cause groups |

The gate FAIL is the correct result: the six Critical items are RTL defects whose fix belongs to the design owner;
none is waived. The gate passes only after they are fixed or explicitly waived by the engineer.

Deduplication: PB-C10 (host time-out) merged into PB-03, PB-E05 (fl_rx) merged into PB-14. Lead-reviewer
verification of FACT claims by reading the RTL: PB-02 (m_usb2_dev.sv:53-57, 361-373, 494-514), PB-03
(m_usb2_host.sv:49, 453-468, 684-774), PB-22 (m_usb2_host.sv:521-580, 855-869), PB-34 and PB-36
(m_usb2_spd.sv:455-478), PB-49 (m_usb2_axs.sv:440-505). All confirmed.

## Additional tests (step 9): proposed, approved by the user on 2026-12-17, run one at a time

Tools found: C:/Tools/oss-cad-suite (Verilator 5.053, Yosys, SymbiYosys, Icarus). The MSYS2 Verilator is broken
(missing Perl Pod::Usage). Free disk on C: is 4.4 GB; the project guard R-279 stops at 2 GB.
All tests would run on an exported copy of commit b4e14d2 (`git archive b4e14d2 rtl`) in the session scratchpad,
with new harness files only; no project file would change.

| # | Test | Tool | Proves or disproves | Cost |
|---|---|---|---|---|
| T1 | Lint of the four tops at b4e14d2 (`verilator --lint-only -Wall`) and Yosys synthesis of the five configurations | Verilator, Yosys | refreshes the STALE lint and area evidence (F-060) | ~15 min |
| T2 | Unit harness around m_usb2_dev: send an IN, return the host ACK at real full-speed timing (EOP + 2..7.5 bit turnaround + SYNC + PID, 5 CLK per bit) | Icarus or Verilator | PB-02 | ~1 h |
| T3 | Unit harness around m_usb2_host: low-speed device answering at LS timing (40 CLK per bit) | Icarus or Verilator | PB-03 | ~1 h |
| T4 | SBY bounded checks on m_usb2_spd host reset: cover "device chirp K from 0.003 to 1.2 ms is detected", assert "host chirps end 100-500 us before reset end" (TSCALE reduced) | SymbiYosys | PB-34, PB-36 | ~2 h |
| T5 | SBY on m_usb2_host: periodic start-split with no hub handshake must move to the complete-split schedule | SymbiYosys | PB-22 | ~1 h |
| T6 | Unit harness on m_usb2_axs: one 512-byte OUT packet read with 16-beat bursts must be released | Icarus or Verilator | PB-49, PB-50 | ~1 h |
| T7 | SBY on m_usb2_fifo: flush during an in-flight IN; partial row over mps; fl_rx with queued lengths | SymbiYosys | PB-08, PB-13, PB-14 | ~2 h |

Execution: one job at a time at the user's request (Verilator `-j 1`, make `-j1`, Yosys runs in sequence),
on `git archive b4e14d2` in the scratchpad. Harnesses, logs and synthesis scripts are archived in `tests/`
(`tests/runsim.sh` rebuilds any of T2-T7). T4, T5 and T7 were run as directed Verilator simulations instead of SBY:
the 3 ms to 50 ms timers cannot be reached by a bounded proof at real time. A first synthesis pass used the
behavioural RAM model (35 k RAM flops) and was discarded; the reported pass uses the project SRAM black box.
Two harness faults were found and fixed before the results were accepted: T3 first counted retries as passes
(now one IN token per sample), T7 sign-extended the test bytes (the RAM write is now monitored directly).

### Results

- T1 lint (Verilator 5.053, -Wall, -DVLSIT_SYNTHESIS): 0 errors on the four tops; 405 to 430 warnings each, mostly PINCONNECTEMPTY (137), UNUSEDSIGNAL, SELRANGE (77, in the generated CSR block for absent endpoints), WIDTHTRUNC/EXPAND; also CASEOVERLAP at m_usb2_spd.sv:494 (HP_SUSP casez rows 011? and 01?1 overlap, the first wins) and SYNCASYNCNET on the reset synchronisers (expected).
- T1 synthesis (Yosys 0.69 + slang, FreePDK45 gscl45nm, project ABC script, SRAM black box): all five configurations build. Cells / area: DUAL-OPT0 90 257 / 339 327, DUAL-PIPE 92 273 / 363 058, HOST-OPT0 53 156 / 201 999, MIN-OPT0 32 724 / 126 111, MIN-PIPE 33 141 / 132 357; 6 to 9 % above the 2026-12-02 run (BUG-050..064 fixes since). F-060 area evidence is refreshed; timing is still not analysed.
- T2 (PB-02 CONFIRMED): m_usb2_dev FS bulk IN takes the host ACK only up to 86 CLK after i_tx_done; at 90 CLK and later it cancels the packet. A real FS ACK arrives about 145 CLK after i_tx_done.
- T3 (PB-03 CONFIRMED): m_usb2_host accepts the device data start up to about 170 CLK after the IN token at HS, FS and LS alike. HS limit is 102 CLK (816 bit times); a LS answer starts at least about 400 CLK after the token, so every LS IN times out and is retried three times.
- T4 (PB-34, PB-36 CONFIRMED): a device chirp from T0+3 us to T0+1.2 ms is not seen and the port is enabled at FS; with the chirp at 3.3 ms the host chirps from 3.30 to 3.95 ms and then holds SE0 for 46 ms before enabling HS, while a device reverts to FS after 3 ms of idle.
- T5 (PB-22 CONFIRMED): interrupt IN start-split to a FS device behind a HS hub with no hub handshake: 3 start-splits, 0 complete-splits in 16 microframes, then the channel error event.
- T6 (PB-49, PB-50 CONFIRMED): a 128-byte packet read with two 16-beat bursts is never popped and a third burst reads rows 32-47 past it; a 3-row packet read with a 16-beat burst returns 3 beats, no RLAST, and ARREADY stays low.
- T7 (PB-14, PB-13, PB-08 CONFIRMED): after fl_rx with two packets queued, one bus OP_POP makes the row count 2032 and free 0; a 66-byte babble into a region with 16 free rows writes its last 2 bytes (F0 F1) into row 0, the head of the unread packet; a transmit flush during an IN followed by the ACK commit makes the queue-2 row count 2032.

Full regression rerun (F-062) is the verification owner's job and is not proposed here (disk guard).

## What could not be assessed

- REQ-IF-004 (ULPI response timing including PHY pipeline), REQ-RTL-001 (rule compliance on the final RTL),
  REQ-VER-001 (verification environment): not decidable from the code alone.
- The generated CSR block was sampled per register class, not read line by line.
- Timing closure, power, mapped area on the final RTL: no current STA, power or synthesis run exists.
- Market position: not re-researched; the 2026-11-22 specification review is the source.
