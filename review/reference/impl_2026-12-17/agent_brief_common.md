# Common brief for the subsystem reviewers (implementation review 2026-12-17)

IP folder: C:/HQuan/102_MyGithub/VLSIT_OPEN_IP_CORE/023_USB20_Controller (call it IP/).
Question: does the RTL in IP/rtl implement what IP/spec/VLSIT_USB20_CONTROLLER_HDS.md (the HDS) says, for the requirements assigned to you?

STRICT: read-only. Never edit, create or delete any file except your own output JSON named in your task. Do not run simulators. Python is C:/Users/PC/AppData/Local/Programs/Python/Python312/python.exe if you need to parse something.

Where things are:
- HDS section 3 (lines 181-268): requirement table. Section 6.3 (line 935) protocol behaviour, section 7 (1038) clocks/CDC, section 8 (1073) parameters, section 10.1.x FSMs (1137-2307), 10.3 cycle-level behaviour (2335-5109, big: grep it), 10.4 arbitration (5110), 11 registers (5149), 12 errors (5301), section 15.2 test plan TEST-NNN (5514), 15.3 assertions SVA-NNN (5567), section 19 traceability (5689), section 20 decisions DEC-NNN and assumptions ASM-NNN (5777).
- CSR definitions: IP/spec/csr/regs_usb2.json and IP/spec/csr/CSR_GENERATED.md.
- Known and FIXED bugs BUG-050..BUG-064: IP/verification/docs/bugs.md. Do not report them again unless the fix is incomplete or wrong (then say so and cite the BUG id).
- Already reported by formal on 2026-12-16 (being handled elsewhere; do NOT re-report, you may cite as "formal item N"): (1) m_usb2_lnkrx takes a byte with RXValid=1 and RXActive=0 as a PID; (2) m_usb2_dma mps=0 gives 0 rows/packet and ARLEN wraps to 0xFF; (3) AxLEN/AxCACHE/AxPROT combinational from live u2_dma_cfg while waiting for READY; (4) DMA window checked in bytes but bursts cover whole 4-byte rows; (5) role change while a device packet is queued in the DMA indexes i_hc_dma[8] out of range.
- Test list: IP/verification/tests/usb20/testlist.csv and generators there; requirement-to-test mapping in HDS section 19 and IP/verification/docs/plan_vplan.csv.

Method (per item): open every RTL construct involved (always_ff/always_comb/assign/instances) and cite as rtl/<file>.sv:<start>-<end> (real line numbers you read). Write the behaviour as derived from the code: reset values, normal flow cycle by cycle, back-pressure, simultaneous events, boundary values (0, 1, max, wrap, parameter extremes), error/abort paths. Compare with the HDS and the cited USB 2.0 / UTMI+ / ULPI / AXI / APB rule. Hunt potential bugs in categories: FSM, handshake, counters/pointers, width/sign, FIFO, CSR, reset, clock crossing, combinational, parameters, error handling. A potential bug is FACT only if the code itself shows it with a concrete trigger you can state cycle by cycle; otherwise INFERENCE. Quality over quantity: no speculative noise, no style nits. Severity: Blocker (breaks a primary function / silicon-fatal), Major (must fix before integration), Minor, Observation.

Output: write ONE JSON file (UTF-8) at the path your task names, with this shape:
{
 "group": "<letter>",
 "items": [ {"id":"RI-<L>01","title":"...","reqs":["REQ-..."],"rtl":["rtl/m_x.sv:10-40", ...],
            "behaviour":"step-by-step from the code, >= 300 chars","expected":"HDS section/standard clause and what it says",
            "result":"pass|issue|not-assessable","related":["PB-<L>01","F-<L>01"] } ],
 "pbs": [ {"id":"PB-<L>01","title":"...","location":"rtl/m_x.sv:120-134","trigger":"concrete scenario","behaviour":"what the RTL does",
           "expected":"what it should do + source","impact":"...","severity":"Major","confidence":"FACT|INFERENCE",
           "confirm":"directed test / SVA / formal property that would confirm it","items":["RI-<L>01"],
           "fix":"proposed RTL change and why it works; short SV snippet if it fits"} ],
 "findings": [ {"id":"F-<L>01","area":"one of: application_fit features functions interfaces clock_reset_cdc parameters data_representation asic_feasibility sdc_timing area_power performance software_ease dft security_ras verification_quality documentation integration_effort market_position",
                "severity":"...","label":"FACT|INFERENCE","locator":"HDS section x.y line N; rtl/m_x.sv:L","title":"...","detail":"...","owner":"RTL|specification|verification|SDC/timing|synthesis environment|unknown","action":"...","verdict":"fix|waive|none"} ],
 "matrix": [ {"requirement":"REQ-...","rql_module":"m_a;m_b","rtl_location":"rtl/m_a.sv:L","test_or_property":"TEST-0xx;SVA-0xx","status":"match|mismatch|not implemented|not specified|not verified","comment":"short; if not match name the PB/F id"} ]
}
"findings" are non-bug gaps (HDS vs RTL text disagreements, missing test coverage for a requirement, doc errors). Every requirement assigned to you must get exactly one matrix row. Every item with result "issue" must list at least one related PB/F id; every PB must list at least one item.
Your final message: a 10-line summary (items count by result, PBs with severity/confidence, the top 3 concerns). Keep the JSON as the main deliverable.
