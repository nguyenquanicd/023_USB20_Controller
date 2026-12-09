# USB 2.0 controller: review documents

| Item | Value |
|---|---|
| Document | review/USB20_REVIEW_ALL.md |
| Merged | 2026-12-09, on the user's request, from the nine Markdown files that were in `review/` and `review/2026-12-09_dma_repro/` |
| Content | The text of each original is unchanged. Changes: the first heading of each file became the chapter heading, other headings moved down two levels, and Markdown links between the merged files now point to the chapters. Text mentions of the old file names stay as written; the table below maps them. |
| Not merged | `review/reference/` (JSON inventories, scorecards, generator sources, `response_verification_2026-11-22.md`) and the probe scripts of `review/2026-12-09_dma_repro/` |
| Status | The chapters are what their original files said on their dates; none was updated. Chapter C3 is the approved plan of 2026-12-09; the state of that work is in `verification/docs/bugs.md` and the specification (DEC-050 to DEC-054). No human reviewed the merge. |

## Contents

| Chapter | Original file | Date | Lines |
|---|---|---|---|
| [A1. Specification review 2026-11-20 - full bilingual review](#a1-specification-review-2026-11-20---full-bilingual-review) | `REVIEW_USB20_CONTROLLER.md` | 2026-11-20 | 385 |
| [A2. Specification review 2026-11-20 - dated report](#a2-specification-review-2026-11-20---dated-report) | `vlsit_spec_2026-11-20.md` | 2026-11-20 | 359 |
| [A3. Specification review 2026-11-22 - full bilingual review](#a3-specification-review-2026-11-22---full-bilingual-review) | `REVIEW_USB20_CONTROLLER_2026-11-22.md` | 2026-11-22 | 256 |
| [A4. Specification review 2026-11-22 - dated report](#a4-specification-review-2026-11-22---dated-report) | `vlsit_spec_2026-11-22.md` | 2026-11-22 | 339 |
| [B1. RTL report](#b1-rtl-report) | `RTL_REPORT.md` | 2026-11-21 | 210 |
| [C1. Change plan: compatibility with commercial UTMI+/ULPI PHYs](#c1-change-plan-compatibility-with-commercial-utmiulpi-phys) | `2026-11-25_phy_compat_change_plan.md` | 2026-11-25 | 87 |
| [C2. Change plan: UTMI+ wake from suspend with CLK-PHY stopped](#c2-change-plan-utmi-wake-from-suspend-with-clk-phy-stopped) | `2026-11-26_utmi_clkstop_wake_change_plan.md` | 2026-11-26 | 130 |
| [C3. Change plan: DMA, flush and completion defects](#c3-change-plan-dma-flush-and-completion-defects) | `2026-12-09_dma_abort_change_plan.md` | 2026-12-09 | 186 |
| [C4. Reproduction of the DMA findings (BUG-054 to BUG-059)](#c4-reproduction-of-the-dma-findings-bug-054-to-bug-059) | `2026-12-09_dma_repro/README.md` | 2026-12-09 | 28 |

## Part A. Specification reviews (2026-11-20 and 2026-11-22)

### A1. Specification review 2026-11-20 - full bilingual review

Source: `review/REVIEW_USB20_CONTROLLER.md`, 385 lines, dated 2026-11-20. Original text kept; headings moved down two levels.

Original title: Specification review: USB 2.0 Controller / Đánh giá đặc tả: USB 2.0 Controller

| Field / Trường | Value / Giá trị |
|---|---|
| IP | USB 2.0 Controller (device, host, dual-role; UTMI+ or ULPI) |
| Specification reviewed | C:\HQuan\102_MyGithub\VLSIT_OPEN_IP_CORE\023_USB20_Controller\../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md |
| Revision and date | version 0.1 draft, 2026-11-20 |
| Reviewer | Claude (skill vlsit-ip-spec-review) |
| Review date | 2026-11-20 |
| Verdict / Kết luận | Conditional (weighted 2.95) |

Precedence: rule.md overrides SKILL.md, and SKILL.md overrides the files under reference/, when they differ. / Thứ tự ưu tiên: rule.md thắng SKILL.md, SKILL.md thắng các file trong reference/ khi khác nhau.

#### 1. Executive summary / Tóm tắt điều hành

**EN.** FACT: the specification (version 0.1) defines a synthesizable USB 2.0 controller with device, host and dual-role operation, UTMI+ or ULPI PHY interfaces, an APB4 register block of 44 registers, AXI4 master DMA or AXI4 slave with DMA handshake, and 23 features; 59 requirements are each traced to a test. The review finds one Blocker, 12 Major findings, 16 Minor findings and 5 Observations. The Blocker is the missing safe clock-domain crossing for the multi-bit endpoint and channel registers (F-001). The three actions that matter most are: define a held-data crossing for the CSR banks (F-001, F-002), obtain official UTMI+, ULPI and AXI4 texts and finish the ULPI low power, split and UTMI+ mode tables (F-004 to F-008), and add the RAM bandwidth, turnaround budget and PHY timing numbers (F-003, F-009, F-010).

**VI.** FACT: spec (phiên bản 0.1) định nghĩa USB 2.0 controller synthesize được với device, host và dual-role, giao diện PHY UTMI+ hoặc ULPI, khối thanh ghi APB4 gồm 44 thanh ghi, DMA AXI4 master hoặc AXI4 slave với DMA handshake, và 23 feature; 59 yêu cầu đều được truy vết tới test. Review thấy một Blocker, 12 phát hiện Major, 16 phát hiện Minor và 5 Observation. Blocker là thiếu crossing clock-domain an toàn cho thanh ghi endpoint và channel nhiều bit (F-001). Ba việc quan trọng nhất: định nghĩa crossing giữ dữ liệu cho các bank CSR (F-001, F-002), lấy bản chính thức của UTMI+, ULPI và AXI4 rồi hoàn thiện bảng ULPI low power, split và chế độ UTMI+ (F-004 đến F-008), và bổ sung số băng thông RAM, ngân sách turnaround và timing PHY (F-003, F-009, F-010).

##### 1.1 Top findings / Phát hiện quan trọng nhất

| ID | Severity | Locator | Finding (EN) | Phát hiện (VI) | Action |
|---|---|---|---|---|---|
| F-001 | Blocker | section 7.2 CDC-001, CDC-003, section 11.3 (u2_epi_*, u2_epo_*, u2_hc_* banks), section 11.2 S13 and S15 | FACT: CDC-001 says the bundled values change only while the core is disabled, but S13, S15 and S17 of section 11.2 write ep_en, ch_en, set_nak, set_d0, stall and port_rst while core_en = 1, and section 11.3 routes the whole u2_epi_*, u2_epo_* and u2_hc_* banks (about 3 800 control flip-flops at the default counts, proxy from regs_usb2.json) through CDC-001 and CDC-003, which are a level synchronizer and a pulse synchronizer. No structure carries a 32-bit field such as u2_epi_dma.addr safely from CLK-BUS to CLK-PHY. | FACT: CDC-001 nói các giá trị chỉ đổi khi core bị tắt, nhưng S13, S15 và S17 ở mục 11.2 ghi ep_en, ch_en, set_nak, set_d0, stall và port_rst khi core_en = 1, và mục 11.3 đưa toàn bộ bank u2_epi_*, u2_epo_*, u2_hc_* (khoảng 3 800 flip-flop điều khiển ở số lượng mặc định, proxy từ regs_usb2.json) qua CDC-001 và CDC-003, tức bộ đồng bộ level và pulse. Không có cấu trúc nào truyền an toàn trường 32 bit như u2_epi_dma.addr từ CLK-BUS sang CLK-PHY. | Define a request and acknowledge handshake per bank entry (data held stable while the toggle crosses), or keep the endpoint and channel registers in CLK-PHY and write them from CLK-BUS through an asynchronous FIFO; update CDC-001 and CDC-003 and the CDC verification. |
| F-002 | Major | section 7.2 CDC-002, section 11.3 (xsize, pkt_cnt, addr are rwi), section 10.2 OP-007 | FACT: xsize, pkt_cnt and the DMA address are counted down or advanced by hardware (section 11.3, rwi), and CDC-002 transfers status as synchronized levels. INFERENCE: a software read of a 19-bit counter that changes at packet rate can return a mixed value, and the rule that a software write wins over a hardware load can drop one decrement. | FACT: xsize, pkt_cnt và địa chỉ DMA do hardware đếm xuống hoặc tăng (mục 11.3, rwi) và CDC-002 truyền status dạng level đồng bộ. INFERENCE: phần mềm đọc counter 19 bit đổi theo tốc độ gói có thể nhận giá trị lẫn bit, và quy tắc phần mềm ghi thắng hardware load có thể làm mất một lần giảm. | Snapshot the counters in CLK-PHY and cross them with the same handshake as F-001, and state how a lost load is repeated. |
| F-003 | Major | section 10.4 (bandwidth check), section 7.1 (CLK-PHY 30 MHz), section 10.5 MEM-001 | INFERENCE: section 10.4 shows 50 % use of 240 MB/s (32 bits at 60 MHz). With PARA_USB2_UTMI_W = 16 the RAM is in CLK-PHY at 30 MHz (section 7.1), so one port gives 120 MB/s while the packet engine needs 60 MB/s and the bus side up to 60 MB/s, which is 100 % use with no margin for arbitration or double buffering. | INFERENCE: mục 10.4 cho thấy dùng 50 % của 240 MB/s (32 bit ở 60 MHz). Với PARA_USB2_UTMI_W = 16 RAM nằm ở CLK-PHY 30 MHz (mục 7.1), một cổng chỉ cho 120 MB/s trong khi packet engine cần 60 MB/s và phía bus tới 60 MB/s, tức 100 % và không còn dư cho arbitration hay double buffering. | Add a bandwidth table per configuration, and either widen the RAM word to 64 bits when UTMI+ is 16 bits, run the RAM on a faster clock, or limit the 16-bit configuration to full-speed traffic. |
| F-004 | Major | TBD-005, section 7.4, section 10.1.7 (ulpi_if FSM), section 6.3 (ULPI register access) | FACT: TBD-005 leaves the ULPI low power mode open, section 7.4 says the PHY clock stops in suspend, and the ulpi_if FSM has no low-power, wake or reset state. INFERENCE: without them the link cannot enter suspend or L1 in a ULPI build, nor detect resume while CLK-PHY is stopped. | FACT: TBD-005 để mở ULPI low power mode, mục 7.4 nói clock PHY dừng khi suspend, và FSM ulpi_if không có state low-power, wake hay reset. INFERENCE: thiếu chúng thì build ULPI không vào được suspend hay L1 và không phát hiện được resume khi CLK-PHY dừng. | Read the low power sections of REF-007 (Figures 46 to 49, Table 15), add the states ENUM_ST_UL_LP and ENUM_ST_UL_WAKE and requirements for the stp and dir sequences and the clock restart wait. |
| F-005 | Major | section 6.2 (o_utmi_opmode, o_utmi_xcvrsel, o_utmi_termsel), REQ-IF-001, REF-006 section 2.1.1 | FACT: section 6.2 names OpMode, XcvrSelect and TermSelect but gives no table of the values for high-speed, full-speed, low-speed, preamble, chirp and suspend, and REF-006 section 2.1.1.4 requires TXReady during chirp data. The chirp, level 3 preamble and suspend sequences depend on these values. | FACT: mục 6.2 nêu OpMode, XcvrSelect và TermSelect nhưng không có bảng giá trị cho high-speed, full-speed, low-speed, preamble, chirp và suspend, trong khi REF-006 mục 2.1.1.4 yêu cầu TXReady cả khi gửi chirp. Các chuỗi chirp, preamble level 3 và suspend phụ thuộc các giá trị này. | Add a table from REF-006 and REF-007 that maps each state of the speed FSMs to XcvrSelect, TermSelect, OpMode, DpPulldown and DmPulldown. |

#### 2. Scorecard / Bảng điểm

| Area | Weight | Score | Justification |
|---|---:|---:|---|
| application_fit | 1.0 | 4 | Named product, 23 features each with an application row, explicit excluded list; values are proposals (F-034). |
| features | 1.0 | 4 | Each feature maps to requirements and a test; some requirements rest on open assumptions (F-027). |
| functions | 1.5 | 2 | Two Major gaps (ULPI low power F-004, split F-008) and four Minor gaps in the cycle detail. |
| interfaces | 1.5 | 2 | Three Major findings: UTMI+ encodings (F-005), AXI4 profile against AXI3 text (F-006), unofficial sources (F-007). |
| clock_reset_cdc | 1.5 | 1 | A Blocker: no safe crossing structure for the multi-bit endpoint and channel registers (F-001). |
| parameters | 1.0 | 4 | Parameter table complete with ranges and dependencies; only Minor gaps in checking (F-020, F-021). |
| data_representation | 0.5 | 4 | Quantity table, PID values, descriptor format are defined; no finding. |
| asic_feasibility | 1.5 | 3 | No critical-path statement and the RAM bandwidth limit (F-029, F-003); the clocking itself is synthesizable in principle. |
| sdc_timing | 1.5 | 2 | Two Major findings: interface timing numbers missing (F-010) and the named SDC files absent (F-011). |
| area_power | 1.0 | 3 | Major: no area or power number; a flip-flop proxy is given in this review (F-012). |
| performance | 1.5 | 2 | Two Major findings: RAM bandwidth with 16-bit UTMI+ (F-003) and the underived 24-cycle budget (F-009). |
| software_ease | 1.0 | 3 | Major: custom register model with no driver plan (F-013); the register set, flows and interrupt hierarchy are otherwise workable. |
| dft | 1.0 | 4 | Scan, MBIST and clock-gate test enable are addressed; ports deferred (F-031). |
| security_ras | 1.0 | 4 | Stance is explicit; only Minor findings on RAM soft error and DMA windows (F-017, F-018). |
| verification_quality | 1.5 | 4 | Full requirement to test trace; Minor gaps in interoperability and time scaling (F-026, F-028). |
| documentation | 0.5 | 3 | Major: unofficial and unverified protocol sources (F-007); open items lack owner and date (F-027). |
| integration_effort | 1.0 | 4 | Wrappers, tie-offs and macros are described; no single checklist (F-030). |
| market_position | 1.0 | 3 | Feature set is close to the references, but no area or power evidence to compare (F-032, F-012). |
| **Weighted** | **20.5** | **2.95** | **Verdict: Conditional** |


**EN.** The two lowest scores are clock, reset and CDC (1) because of the Blocker F-001, and functions, interfaces, SDC and performance (2) because each has two or more Major findings. **VI.** Hai điểm thấp nhất là clock, reset và CDC (1) do Blocker F-001, và chức năng, giao diện, SDC và hiệu năng (2) vì mỗi mục có từ hai phát hiện Major trở lên.

#### 3. Application fit / Phù hợp ứng dụng

**EN.** The specification targets a drone flight controller that is a USB device (CDC-ACM, DFU, mass storage) and a host for a UVC camera or LTE modem, and each of the 23 features has an application row with a number (section 1.4). The excluded list is explicit. The design serves this application; the values are still the author's proposals.

**VI.** Spec nhắm flight controller của drone vừa là USB device (CDC-ACM, DFU, mass storage) vừa là host cho camera UVC hoặc modem LTE, và mỗi trong 23 feature có dòng ứng dụng với số đo (mục 1.4). Danh sách loại trừ rõ ràng. Thiết kế phục vụ ứng dụng này; các giá trị vẫn là đề xuất của tác giả.

**Findings**

| ID | Severity | Locator | Statement (EN) | Phát hiện (VI) | Action |
|---|---|---|---|---|---|
| F-034 | Observation | section 1.4, section 1.2, ASM-006 | FACT: section 1.4 gives a measurable need per feature, and ASM-006 records that the drone values (MAVLink 921 600 baud, 6 endpoints, MJPEG 720p30) are proposals that the user has not confirmed. | FACT: mục 1.4 đưa nhu cầu đo được cho mỗi feature, và ASM-006 ghi các giá trị drone (MAVLink 921 600 baud, 6 endpoint, MJPEG 720p30) là đề xuất người dùng chưa xác nhận. | Confirm the values with the product owner and mark them 'confirmed' with a date. |

**Score / Điểm:** application_fit = 4

#### 4. Features / Tính năng

**EN.** Twenty-three features (FEAT-001 to FEAT-023) map to requirements, tests and configurations. Optional features have a parameter and a stated absent or tied-off behavior.

**VI.** Hai mươi ba feature (FEAT-001 đến FEAT-023) ánh xạ tới yêu cầu, test và cấu hình. Feature tùy chọn có tham số và hành vi absent hoặc tied-off được nêu.

No finding in this chapter. Score: 4. / Không có phát hiện trong chương này.

**Score / Điểm:** features = 4

#### 5. Functions and cycle behaviour / Chức năng và hành vi theo chu kỳ

**EN.** Eight FSM tables and diagrams and 37 waveforms describe the device, host, link, ULPI and DMA behavior. The chirp, reset and suspend timings match REF-001. The gaps are the ULPI low power sequence, split timing, the scheduling limits and the numeric time-out and test-mode entry.

**VI.** Tám bảng FSM kèm sơ đồ và 37 waveform mô tả hành vi device, host, link, ULPI và DMA. Timing chirp, reset và suspend khớp REF-001. Khoảng trống là chuỗi ULPI low power, timing split, giới hạn lập lịch, time-out bằng số và cách vào test mode.

**Findings**

| ID | Severity | Locator | Statement (EN) | Phát hiện (VI) | Action |
|---|---|---|---|---|---|
| F-004 | Major | TBD-005, section 7.4, section 10.1.7 (ulpi_if FSM), section 6.3 (ULPI register access) | FACT: TBD-005 leaves the ULPI low power mode open, section 7.4 says the PHY clock stops in suspend, and the ulpi_if FSM has no low-power, wake or reset state. INFERENCE: without them the link cannot enter suspend or L1 in a ULPI build, nor detect resume while CLK-PHY is stopped. | FACT: TBD-005 để mở ULPI low power mode, mục 7.4 nói clock PHY dừng khi suspend, và FSM ulpi_if không có state low-power, wake hay reset. INFERENCE: thiếu chúng thì build ULPI không vào được suspend hay L1 và không phát hiện được resume khi CLK-PHY dừng. | Read the low power sections of REF-007 (Figures 46 to 49, Table 15), add the states ENUM_ST_UL_LP and ENUM_ST_UL_WAKE and requirements for the stp and dir sequences and the clock restart wait. |
| F-008 | Major | REQ-FUNC-017, section 10.1.6 (host_xact), section 10.3 WF-013, REF-001 sections 11.17 to 11.21 | FACT: REQ-FUNC-017 gives the SPLIT PID and the NYET and ERR handshakes only. It has no rule for the earliest and latest complete-split microframe, no retry count, no handling of isochronous MDATA, and the host_xact FSM has one ENUM_ST_HX_SPLIT state; WF-013 is not to scale. | FACT: REQ-FUNC-017 chỉ cho PID SPLIT và handshake NYET, ERR. Không có quy tắc microframe sớm nhất và muộn nhất của complete-split, số lần retry, xử lý MDATA isochronous, và FSM host_xact chỉ có một state ENUM_ST_HX_SPLIT; WF-013 không theo tỷ lệ. | Derive requirements from REF-001 sections 11.17 to 11.21 for the start-split and complete-split scheduling, the TT buffering responses and the retry limit, and split ENUM_ST_HX_SPLIT into start and complete states. |
| F-015 | Minor | REQ-FUNC-034, section 7.2 CDC-001, section 10.3 WF-035 | FACT: REQ-FUNC-034 says o_vbus_pwr_en and o_utmi_drvvbus drop within 2 CLK-BUS cycles, but o_utmi_drvvbus is a CLK-PHY output reached through CDC-001 (WF-035 shows it later) and CLK-PHY can be stopped in suspend. ULPI has no DrvVbus pin. | FACT: REQ-FUNC-034 nói o_vbus_pwr_en và o_utmi_drvvbus hạ trong 2 chu kỳ CLK-BUS, nhưng o_utmi_drvvbus là ngõ ra CLK-PHY đi qua CDC-001 (WF-035 cho thấy nó trễ hơn) và CLK-PHY có thể dừng khi suspend. ULPI không có chân DrvVbus. | Split the requirement: o_vbus_pwr_en within 2 CLK-BUS cycles, o_utmi_drvvbus within a stated number of CLK-PHY cycles or at the next clock restart, and a ULPI OTG control register write for ULPI builds. |
| F-022 | Minor | REQ-FUNC-015, ASM-014, REF-001 section 5.7.4 | FACT: REQ-FUNC-015 has ASM-014 (open) as its source; REF-001 section 5.7.4 limits periodic transfers to 80 % of a high-speed microframe and 90 % of a full-speed or low-speed frame. The requirement does not state the limits or an admission check. | FACT: REQ-FUNC-015 lấy ASM-014 (đang mở) làm nguồn; REF-001 mục 5.7.4 giới hạn transfer periodic ở 80 % microframe high-speed và 90 % frame full-speed hoặc low-speed. Yêu cầu không nêu giới hạn hay kiểm admission. | Add the limits as requirements, with a software-visible refusal or flag when a channel set exceeds them, and close ASM-014. |
| F-023 | Minor | REQ-FUNC-025, REF-001 section 8.7.2 | FACT: REQ-FUNC-025 refers to the bus turn-around time and gives no value in bit times, while REF-001 section 8.7.2 defines the timer start and stop events. | FACT: REQ-FUNC-025 nhắc thời gian bus turn-around và không đưa giá trị theo bit time, trong khi REF-001 mục 8.7.2 định nghĩa sự kiện bắt đầu và dừng của timer. | Add the worst-case turn-around values per speed from REF-001 sections 7.1.18 and 7.1.19. |
| F-024 | Minor | REQ-FUNC-022 (section 3), ASM-017 (section 20), USB package file 'ECN for Core Spec TEST_MODE selector values.pdf' | FACT: REQ-FUNC-022 lists the four test modes and the pattern; ASM-017 leaves the entry through SetFeature(TEST_MODE) open. FACT: the user's USB package contains an ECN on the TEST_MODE selector values that the specification does not cite. | FACT: REQ-FUNC-022 liệt kê bốn test mode và pattern; ASM-017 để mở việc vào test mode bằng SetFeature(TEST_MODE). FACT: gói USB của bạn có một ECN về giá trị selector TEST_MODE mà spec không trích dẫn. | Convert the ECN, add the selector values and the exit action to REQ-FUNC-022, and close ASM-017. |

**Score / Điểm:** functions = 2

#### 6. Interfaces and protocol / Giao diện và giao thức

**EN.** The port table of section 6.2 gives direction, width, clock domain, signal type, reset value and sampling for every port of the four wrappers. The compliance table below checks the statements against the clauses that were read.

**VI.** Bảng port mục 6.2 cho hướng, độ rộng, miền clock, loại tín hiệu, giá trị reset và lấy mẫu của mọi port trong bốn wrapper. Bảng tuân thủ bên dưới đối chiếu các phát biểu với các điều khoản đã đọc.

Compliance table (R-005) / Bảng tuân thủ:

| Requirement | Standard, revision, clause | Specification statement | Verdict |
|---|---|---|---|
| REQ-FUNC-002, REQ-FUNC-003 | USB 2.0 Rev 2.0 (REF-001), 8.3.1, 8.3.5.1, 8.3.5.2, Table 8-1 | PID check by complement; CRC5 residual 01100B; CRC16 residual 1000000000001101B | compliant |
| REQ-FUNC-004 | USB 2.0 Rev 2.0, 8.6.1 | SETUP data stage DATA0 with ACK, sequence bits equal afterwards | compliant |
| REQ-FUNC-006, REQ-FUNC-014 | USB 2.0 Rev 2.0, 7.1.18.1, 7.1.18.2 | 8 bit times minimum, 192 maximum (HS); 2 and 6.5 or 7.5 (FS, LS) | compliant |
| REQ-FUNC-010 | USB 2.0 Rev 2.0, 8.3.3, 8.4.3 | SOF 1 ms +/- 0.0005 ms (FS), 125 us +/- 0.0625 us (HS), 11-bit frame number | compliant |
| REQ-FUNC-011, 012, 013, 024 | USB 2.0 Rev 2.0, 7.1.7.5 | Reset 50 ms, chirp 1.0 to 7.0 ms, hub chirp 40 to 60 us | compliant |
| REQ-FUNC-018, 019, 020 | USB 2.0 Rev 2.0, 7.1.7.6, 7.1.7.7 | 3 ms idle, 5 ms before remote wake, 20 ms resume | compliant |
| REQ-FUNC-021 | USB 2.0 LPM ECN, 2.1, 2.2, 4.1 | EXT 0000B, SubPID 0011B, HIRD 50 us plus 75 us per step; L1 residency and exit timings not stated | not stated (partial) |
| REQ-FUNC-022 | USB 2.0 Rev 2.0, 7.1.20 | Four test modes and the test packet; entry command not stated (ASM-017) | deviation: entry not stated |
| REQ-FUNC-017 | USB 2.0 Rev 2.0, 8.4.2, 11.17 to 11.21 | SPLIT PID 1000B; scheduling and retry rules not stated | not stated (partial) |
| REQ-FUNC-015 | USB 2.0 Rev 2.0, 5.7.4 | Periodic limits of 80 % and 90 % not stated | not stated |
| REQ-FUNC-025 | USB 2.0 Rev 2.0, 8.7.2 | Time-out by turn-around time, no numbers | not stated |
| REQ-FUNC-034 | USB 2.0 Rev 2.0, 7.2.1.2.1 | Host over-current protection with a report to software | compliant |
| REQ-IF-001, REQ-IF-002 | UTMI+ Rev 1.0, 2, 2.1.1 (unofficial copy) | Levels 0 to 3, 8 and 16 bit, LineState filtering; encodings not stated | not stated (partial) |
| REQ-IF-003, REQ-IF-004 | ULPI Rev 1.1 (unofficial copy), Tables 6 to 10 listed, text not read in depth | TX CMD, RX CMD, register access, pipeline delays | not stated (not verified) |
| REQ-IF-005 | AMBA APB IHI 0024 Issue D, 3.1 to 3.4 | APB4 with PSTRB, PPROT, PSLVERR through the generator | compliant |
| REQ-IF-006, REQ-IF-007 | AMBA AXI IHI 0022 v1.0 text (AXI3 era); AXI4 Issue H.c not available | INCR bursts of at most 16 beats, 4 KB rule | unsupported (no AXI4 text) |

**Findings**

| ID | Severity | Locator | Statement (EN) | Phát hiện (VI) | Action |
|---|---|---|---|---|---|
| F-005 | Major | section 6.2 (o_utmi_opmode, o_utmi_xcvrsel, o_utmi_termsel), REQ-IF-001, REF-006 section 2.1.1 | FACT: section 6.2 names OpMode, XcvrSelect and TermSelect but gives no table of the values for high-speed, full-speed, low-speed, preamble, chirp and suspend, and REF-006 section 2.1.1.4 requires TXReady during chirp data. The chirp, level 3 preamble and suspend sequences depend on these values. | FACT: mục 6.2 nêu OpMode, XcvrSelect và TermSelect nhưng không có bảng giá trị cho high-speed, full-speed, low-speed, preamble, chirp và suspend, trong khi REF-006 mục 2.1.1.4 yêu cầu TXReady cả khi gửi chirp. Các chuỗi chirp, preamble level 3 và suspend phụ thuộc các giá trị này. | Add a table from REF-006 and REF-007 that maps each state of the speed FSMs to XcvrSelect, TermSelect, OpMode, DpPulldown and DmPulldown. |
| F-006 | Major | ASM-007, REQ-IF-006, REQ-IF-007, REF-010, section 2.3 | FACT: the only AXI text in md_doc is AXI v1.0 (AXI3 era); ASM-007 limits the profile to INCR bursts of at most 16 beats with no lock, QoS, region or user. INFERENCE: AXI4 behavior (for example awlen of 8 bits and the 4 KB rule wording) cannot be checked against a source. | FACT: văn bản AXI duy nhất trong md_doc là AXI v1.0 (thời AXI3); ASM-007 giới hạn profile ở burst INCR tối đa 16 beat, không lock, QoS, region, user. INFERENCE: hành vi AXI4 (ví dụ awlen 8 bit và cách viết luật 4 KB) không kiểm được với nguồn. | Add the AXI4 standard (IHI 0022 Issue H.c) to md_doc and recheck REQ-IF-006 and REQ-IF-007, or state the profile as AXI3-compatible only. |
| F-016 | Minor | REQ-FUNC-023, section 11.2 S05, section 6.2 ULPI ports | INFERENCE: the ULPI port list has no ID pin and the UTMI+ port list has i_utmi_iddig, so in a ULPI build the ID indication must come from the PHY status byte and the ID pull-up from a PHY register write; REQ-FUNC-023 and S05 do not say which register or bit. | INFERENCE: danh sách port ULPI không có chân ID trong khi UTMI+ có i_utmi_iddig, nên ở build ULPI chỉ báo ID phải đến từ byte status của PHY và pull-up ID từ ghi thanh ghi PHY; REQ-FUNC-023 và S05 không nói thanh ghi hay bit nào. | State the ULPI register and RX CMD field for ID, and add the PHY register writes to the initialization flow. |

**Score / Điểm:** interfaces = 2

#### 7. Clock, reset and CDC / Clock, reset và CDC

**EN.** Two asynchronous domains (CLK-PHY, CLK-BUS), two resets and six crossings are listed with structures. The structures fit one-bit levels, pulses and the FIFO bus port, but not the multi-bit endpoint and channel registers that make most of the CSR.

**VI.** Hai miền bất đồng bộ (CLK-PHY, CLK-BUS), hai reset và sáu crossing được liệt kê kèm cấu trúc. Các cấu trúc phù hợp với level một bit, pulse và cổng FIFO bus, nhưng không phù hợp với thanh ghi endpoint và channel nhiều bit chiếm phần lớn CSR.

**Findings**

| ID | Severity | Locator | Statement (EN) | Phát hiện (VI) | Action |
|---|---|---|---|---|---|
| F-001 | Blocker | section 7.2 CDC-001, CDC-003, section 11.3 (u2_epi_*, u2_epo_*, u2_hc_* banks), section 11.2 S13 and S15 | FACT: CDC-001 says the bundled values change only while the core is disabled, but S13, S15 and S17 of section 11.2 write ep_en, ch_en, set_nak, set_d0, stall and port_rst while core_en = 1, and section 11.3 routes the whole u2_epi_*, u2_epo_* and u2_hc_* banks (about 3 800 control flip-flops at the default counts, proxy from regs_usb2.json) through CDC-001 and CDC-003, which are a level synchronizer and a pulse synchronizer. No structure carries a 32-bit field such as u2_epi_dma.addr safely from CLK-BUS to CLK-PHY. | FACT: CDC-001 nói các giá trị chỉ đổi khi core bị tắt, nhưng S13, S15 và S17 ở mục 11.2 ghi ep_en, ch_en, set_nak, set_d0, stall và port_rst khi core_en = 1, và mục 11.3 đưa toàn bộ bank u2_epi_*, u2_epo_*, u2_hc_* (khoảng 3 800 flip-flop điều khiển ở số lượng mặc định, proxy từ regs_usb2.json) qua CDC-001 và CDC-003, tức bộ đồng bộ level và pulse. Không có cấu trúc nào truyền an toàn trường 32 bit như u2_epi_dma.addr từ CLK-BUS sang CLK-PHY. | Define a request and acknowledge handshake per bank entry (data held stable while the toggle crosses), or keep the endpoint and channel registers in CLK-PHY and write them from CLK-BUS through an asynchronous FIFO; update CDC-001 and CDC-003 and the CDC verification. |
| F-002 | Major | section 7.2 CDC-002, section 11.3 (xsize, pkt_cnt, addr are rwi), section 10.2 OP-007 | FACT: xsize, pkt_cnt and the DMA address are counted down or advanced by hardware (section 11.3, rwi), and CDC-002 transfers status as synchronized levels. INFERENCE: a software read of a 19-bit counter that changes at packet rate can return a mixed value, and the rule that a software write wins over a hardware load can drop one decrement. | FACT: xsize, pkt_cnt và địa chỉ DMA do hardware đếm xuống hoặc tăng (mục 11.3, rwi) và CDC-002 truyền status dạng level đồng bộ. INFERENCE: phần mềm đọc counter 19 bit đổi theo tốc độ gói có thể nhận giá trị lẫn bit, và quy tắc phần mềm ghi thắng hardware load có thể làm mất một lần giảm. | Snapshot the counters in CLK-PHY and cross them with the same handshake as F-001, and state how a lost load is repeated. |
| F-019 | Minor | section 7.3, section 11.2 S18, CDC-005, u2_sts.phy_clk_ok | FACT: section 7.3 gives reset sequencing for running clocks, but the PHY may stop CLK-PHY in ULPI low power mode (section 7.1) and the soft-reset pulse crosses through CDC-005 into CLK-PHY. INFERENCE: with the clock stopped a soft reset never completes, and S18 does not check phy_clk_ok. | FACT: mục 7.3 mô tả trình tự reset khi clock chạy, nhưng PHY có thể dừng CLK-PHY ở ULPI low power mode (mục 7.1) và xung soft-reset đi qua CDC-005 vào CLK-PHY. INFERENCE: khi clock dừng, soft reset không bao giờ xong, và S18 không kiểm phy_clk_ok. | State the stopped-clock behavior of i_rst_n_phy and the soft reset, require phy_clk_ok = 1 in S18, and add a timeout flag. |

**Score / Điểm:** clock_reset_cdc = 1

#### 8. Parameters and data / Tham số và biểu diễn dữ liệu

**EN.** Fifteen parameters have defaults, ranges, dependencies and effects, and the quantity table and the descriptor format define widths and encodings. The gaps are the checking of illegal values and the FIFO size rule.

**VI.** Mười lăm tham số có mặc định, dải, phụ thuộc và tác động, và bảng đại lượng cùng định dạng descriptor xác định độ rộng và encoding. Khoảng trống là việc kiểm tra giá trị sai và quy tắc kích thước FIFO.

**Findings**

| ID | Severity | Locator | Statement (EN) | Phát hiện (VI) | Action |
|---|---|---|---|---|---|
| F-020 | Minor | REQ-PARAM-001, ASM-011, section 11.1 (repeated register groups) | FACT: REQ-PARAM-001 and ASM-011 leave illegal values undefined, and section 11.1 requires the integrator to tie each generated PARA_U2_xx_COUNT (19 banks) to PARA_USB2_NUM_EP, NUM_HC or NUM_DMA_CH. INFERENCE: a mismatch between a bank count and the engines produces silent address or endpoint errors. | FACT: REQ-PARAM-001 và ASM-011 để giá trị sai không xác định, và mục 11.1 yêu cầu integrator gán từng PARA_U2_xx_COUNT (19 bank) bằng PARA_USB2_NUM_EP, NUM_HC hoặc NUM_DMA_CH. INFERENCE: lệch giữa số bank và engine gây lỗi địa chỉ hoặc endpoint im lặng. | Derive all bank counts inside the core from three parameters and add a synthesizable-neutral elaboration check module reported by lint. |
| F-021 | Minor | section 4 (illegal combinations), section 8 PARA_USB2_FIFO_DEPTH, ASM-005, CFG-MIN | INFERENCE: the rule requires only one maximum packet (256 words), while high-bandwidth isochronous is always present (ASM-005) with up to three 1 024-byte transactions per microframe (768 words) and dbuf doubles each region; CFG-MIN uses 256 words. | INFERENCE: quy tắc chỉ yêu cầu một gói tối đa (256 word), trong khi isochronous băng thông cao luôn có (ASM-005) với tối đa ba giao dịch 1 024 byte mỗi microframe (768 word) và dbuf nhân đôi mỗi vùng; CFG-MIN dùng 256 word. | Define the minimum region size as a function of endpoint type, mult and dbuf, and make the check part of REQ-PARAM-001. |

**Score / Điểm:** parameters = 4, data_representation = 4

#### 9. ASIC feasibility / Khả thi ASIC

**EN.** Synthesizability: the structure follows the VLSIT rules, with one module per function and library cells for the RAM and synchronizers. Clock and reset architecture: two domains with synchronized release. CDC and RDC: see chapter 7. Timing path: not assessed in numbers because no synthesis input exists; the likely critical paths are listed in F-029.

**VI.** Synthesizability: cấu trúc theo rule VLSIT, mỗi module một chức năng và dùng library cell cho RAM và synchronizer. Kiến trúc clock và reset: hai miền với release đồng bộ. CDC và RDC: xem chương 7. Đường timing: chưa đánh giá bằng số vì chưa có đầu vào synthesis; các đường tới hạn có khả năng nằm ở F-029.

**Findings**

| ID | Severity | Locator | Statement (EN) | Phát hiện (VI) | Action |
|---|---|---|---|---|---|
| F-029 | Minor | section 14.3, section 13, section 10.4 | FACT: section 14.3 leaves the frontend, libraries and corners to the RTL stage, and section 13 gives the CLK-PHY target of 60 MHz without naming a path. INFERENCE: the CRC16 update per byte, the RAM arbitration with the 20-cycle budget and the token decode are the likely critical paths and no pipeline split is stated. | FACT: mục 14.3 để frontend, library và corner cho giai đoạn RTL, và mục 13 đưa mục tiêu CLK-PHY 60 MHz mà không nêu đường nào. INFERENCE: cập nhật CRC16 mỗi byte, arbitration RAM trong ngân sách 20 chu kỳ và token decode là các đường tới hạn có khả năng và không có phân tầng pipeline nào được nêu. | List the expected critical paths with a pipeline stage count each, and require a synthesis run of one reference configuration before RTL sign-off. |

**Score / Điểm:** asic_feasibility = 3

#### 10. SDC and timing / SDC và timing

**EN.** Clocks, the asynchronous clock groups and five exceptions are tabulated with their rationale. The interface input and output delays are open and the SDC files are not delivered.

**VI.** Clock, nhóm clock bất đồng bộ và năm exception được lập bảng kèm lý do. Input và output delay của giao diện còn mở và file SDC chưa được giao.

**Findings**

| ID | Severity | Locator | Statement (EN) | Phát hiện (VI) | Action |
|---|---|---|---|---|---|
| F-010 | Major | section 17.1.2, TBD-007 | FACT: the rows of section 17.1.2 for the UTMI+ and ULPI pins say TBD-007 and name REF-007 Table 5 as the source to apply. Interface timing is the first path that fails at 60 MHz. | FACT: các hàng mục 17.1.2 cho chân UTMI+ và ULPI ghi TBD-007 và nêu Table 5 của REF-007 là nguồn cần áp dụng. Timing giao diện là đường đầu tiên hỏng ở 60 MHz. | Transcribe the input and output delay and clock jitter values of REF-007 Table 5 and the UTMI+ timing into the table, and derive the set_input_delay and set_output_delay values. |
| F-011 | Major | section 17.1.1 (sdc/usb2_clocks.sdc), section 17.1.2 (sdc/usb2_io.sdc), folder inventory | FACT: sections 17.1.1 and 17.1.2 name sdc/usb2_clocks.sdc and sdc/usb2_io.sdc as constraint sources, and the folder 023_USB20_Controller has no sdc or constraints directory (folder inventory, appendix). | FACT: mục 17.1.1 và 17.1.2 nêu sdc/usb2_clocks.sdc và sdc/usb2_io.sdc là nguồn constraint, và thư mục 023_USB20_Controller không có thư mục sdc hay constraints (kiểm kê thư mục, phụ lục). | Deliver the two SDC files with the specification, or change the text to say that they are produced with the RTL. |

**Score / Điểm:** sdc_timing = 2

#### 11. Area and power / Diện tích và công suất

**EN.** Area and power have no stated number. The proxy table below is computed in this review from the CSR workbook JSON; it is a flip-flop and storage count, not a mapped area.

**VI.** Diện tích và công suất không có số. Bảng proxy bên dưới được tính trong review này từ JSON của workbook CSR; đó là số flip-flop và bộ nhớ, không phải diện tích đã map.

Proxy table (label: proxy, no mapped area; no library or corner) / Bảng proxy:

| Item | Default counts | Maximum counts | Basis |
|---|---|---|---|
| CSR control flip-flops (rw, rwi, w1c bits) | 3 802 | 6 868 | regs_usb2.json; banks 9 endpoint, 8 channel, 4 DMA (default) and 16 each (maximum) |
| CSR status inputs (ro bits, not flip-flops) | 291 | 355 | same source |
| FIFO RAM | 4 KB (1 024 x 32) | 128 KB (32 768 x 32) | PARA_USB2_FIFO_DEPTH default and maximum |
| Crossing FIFO MEM-002 | 2 x 8 x 36 = 576 bits | same | section 10.5 |

**Findings**

| ID | Severity | Locator | Statement (EN) | Phát hiện (VI) | Action |
|---|---|---|---|---|---|
| F-012 | Major | PPA-002, PPA-003, PPA-004, section 13 | FACT: PPA-003 and PPA-004 are goals with no number, and area is deferred to synthesis. proxy: the CSR holds 3 802 control flip-flops at the default counts (9 endpoint, 8 channel, 4 DMA entries) and 6 868 at the maximum counts (regs_usb2.json, rw, rwi and w1c bits) plus a 4 KB RAM; the host channel registers duplicate the device endpoint registers, whereas REF-011 table 3-4 reuses the device registers as host registers to save area. | FACT: PPA-003 và PPA-004 chỉ là mục tiêu không có số, diện tích để dành cho synthesis. proxy: CSR có 3 802 flip-flop điều khiển ở số lượng mặc định (9 endpoint, 8 channel, 4 DMA) và 6 868 ở số lượng tối đa (regs_usb2.json, các bit rw, rwi, w1c) cộng RAM 4 KB; thanh ghi host channel lặp lại thanh ghi endpoint thiết bị, trong khi REF-011 bảng 3-4 dùng lại thanh ghi thiết bị làm thanh ghi host để tiết kiệm diện tích. | Record the proxy table (flip-flops, RAM bits, wide muxes) per configuration with its assumptions, state a power activity assumption, and evaluate sharing the device and host register banks. |

**Score / Điểm:** area_power = 3

#### 12. Performance and throughput / Hiệu năng và thông lượng

**EN.** The specification quantifies the isochronous goal (24.576 MB/s), the response limit (192 bit times, 20-cycle budget), the SOF period and the over-current response. The RAM bandwidth in the 16-bit configuration and the derivation of the turnaround budget are not shown.

**VI.** Spec định lượng mục tiêu isochronous (24,576 MB/s), giới hạn phản hồi (192 bit time, ngân sách 20 chu kỳ), chu kỳ SOF và thời gian đáp ứng over-current. Băng thông RAM ở cấu hình 16 bit và cách suy ra ngân sách turnaround chưa được trình bày.

**Findings**

| ID | Severity | Locator | Statement (EN) | Phát hiện (VI) | Action |
|---|---|---|---|---|---|
| F-003 | Major | section 10.4 (bandwidth check), section 7.1 (CLK-PHY 30 MHz), section 10.5 MEM-001 | INFERENCE: section 10.4 shows 50 % use of 240 MB/s (32 bits at 60 MHz). With PARA_USB2_UTMI_W = 16 the RAM is in CLK-PHY at 30 MHz (section 7.1), so one port gives 120 MB/s while the packet engine needs 60 MB/s and the bus side up to 60 MB/s, which is 100 % use with no margin for arbitration or double buffering. | INFERENCE: mục 10.4 cho thấy dùng 50 % của 240 MB/s (32 bit ở 60 MHz). Với PARA_USB2_UTMI_W = 16 RAM nằm ở CLK-PHY 30 MHz (mục 7.1), một cổng chỉ cho 120 MB/s trong khi packet engine cần 60 MB/s và phía bus tới 60 MB/s, tức 100 % và không còn dư cho arbitration hay double buffering. | Add a bandwidth table per configuration, and either widen the RAM word to 64 bits when UTMI+ is 16 bits, run the RAM on a faster clock, or limit the 16-bit configuration to full-speed traffic. |
| F-009 | Major | PERF-002, section 6.3 (ULPI), REF-007 Tables 8 to 10, REQ-FUNC-006, REQ-FUNC-014 | FACT: PERF-002 gives an internal budget of 20 CLK-PHY cycles for a handshake start within 192 bit times (24 cycles) including the ULPI pipeline. INFERENCE: REF-007 Tables 8 to 10 (PHY pipeline delays, link decision times) are not applied, and the path token decode to first RAM byte to TXValid has no cycle count, so the figure is a claim. | FACT: PERF-002 cho ngân sách nội bộ 20 chu kỳ CLK-PHY để bắt đầu handshake trong 192 bit time (24 chu kỳ) gồm cả pipeline ULPI. INFERENCE: Table 8 đến 10 của REF-007 (trễ pipeline PHY, thời gian quyết định của link) chưa được áp dụng, và đường token decode đến byte RAM đầu tiên đến TXValid không có số chu kỳ, nên con số chỉ là khẳng định. | Add a cycle budget table per response path for UTMI+ 8-bit, UTMI+ 16-bit and ULPI, using the pipeline delays of REF-006 and REF-007. |

**Score / Điểm:** performance = 2

#### 13. Software and application ease / Dễ lập trình và ứng dụng

**EN.** The register model (44 registers, banks, interrupt set with raw, enable, injection and status, summary registers) and the 19-step flow of section 11.2 are workable; initialization, error clearing and interrupt service are described. The model is new, so no existing driver applies.

**VI.** Mô hình thanh ghi (44 thanh ghi, bank, bộ ngắt raw, enable, injection, status, thanh ghi tóm tắt) và flow 19 bước ở mục 11.2 dùng được; khởi tạo, xóa lỗi và phục vụ ngắt đã mô tả. Mô hình là mới nên chưa có driver sẵn.

**Findings**

| ID | Severity | Locator | Statement (EN) | Phát hiện (VI) | Action |
|---|---|---|---|---|---|
| F-013 | Major | section 11.1, REF-011, section 11.2 | FACT: the CSR is a new 44-register map (REF-005); REF-011 is only a design reference. INFERENCE: Linux gadget and host stacks, TinyUSB and vendor HALs expect a known controller register model, so the firmware team must write and verify a driver, which the specification does not budget or describe. | FACT: CSR là bản đồ 44 thanh ghi mới (REF-005); REF-011 chỉ là tham chiếu thiết kế. INFERENCE: stack Linux gadget và host, TinyUSB và HAL của hãng mong đợi mô hình thanh ghi controller đã biết, nên đội firmware phải viết và kiểm driver, điều spec không dự trù hay mô tả. | Add a software integration section: driver scope, a register-level state-machine reference for EP0, a statement of compatibility, and an option to provide a compatibility view of a known controller. |
| F-014 | Minor | section 11.3 closing paragraph | FACT: section 11.3 says the IP repeats a lost load, 'a count-down update is re-applied in the next cycle'. INFERENCE: the repeated value depends on whether software wrote xsize or the hardware had counted, and the text does not say which wins. | FACT: mục 11.3 nói IP lặp lại lần load bị mất, 'cập nhật giảm được áp dụng lại ở chu kỳ sau'. INFERENCE: giá trị lặp phụ thuộc phần mềm vừa ghi xsize hay hardware vừa đếm, và văn bản không nói bên nào thắng. | Define per rwi field who wins and how the hardware reapplies, and add an assertion. |

**Score / Điểm:** software_ease = 3

#### 14. DFT / DFT

**EN.** Scan eligibility, the clock-gate test enable, MBIST position and ATPG exclusions are stated; the DFT ports are deferred to the SoC flow (TBD-009).

**VI.** Scan, test enable của clock gate, vị trí MBIST và loại trừ ATPG đã nêu; port DFT hoãn cho flow SoC (TBD-009).

**Findings**

| ID | Severity | Locator | Statement (EN) | Phát hiện (VI) | Action |
|---|---|---|---|---|---|
| F-031 | Observation | section 16, TBD-009 | FACT: section 16 defers the scan ports to TBD-009 and the RAM bypass and MBIST to the SoC memory flow, with CLK-PHY stopped by the PHY replaced by the scan clock. | FACT: mục 16 để các port scan cho TBD-009 và bypass RAM, MBIST cho memory flow của SoC, với CLK-PHY do PHY dừng được thay bằng scan clock. | Name the scan clock mux ownership and the RAM bypass wrapper requirement before RTL. |

**Score / Điểm:** dft = 4

#### 15. Security and RAS / An toàn và độ tin cậy

**EN.** Stance: untrusted USB data, CSR privilege check, no key material, no ECC, no integrity level. Error containment is by flags, time-outs, flush and DMA stop.

**VI.** Lập trường: dữ liệu USB không tin cậy, kiểm quyền CSR, không có khóa, không ECC, không integrity level. Cô lập lỗi bằng cờ, time-out, flush và dừng DMA.

**Findings**

| ID | Severity | Locator | Statement (EN) | Phát hiện (VI) | Action |
|---|---|---|---|---|---|
| F-017 | Minor | section 18 (ECC/parity row), TBD-010 | INFERENCE: section 18 says a RAM soft error is detected by the CRC of the next packet on the wire side. The CRC16 is generated over the bytes read from the RAM at transmit time, so a flipped bit produces a valid CRC and is not detected; a receive-side flip happens after the CRC check. | INFERENCE: mục 18 nói lỗi mềm RAM được phát hiện bởi CRC của gói kế tiếp phía wire. CRC16 được sinh trên byte đọc từ RAM lúc truyền, nên bit bị lật vẫn cho CRC hợp lệ và không bị phát hiện; lật ở phía nhận xảy ra sau khi kiểm CRC. | Correct the statement and decide TBD-010: add one parity bit per RAM word with an error flag and a fail-safe response for the drone product, or document the residual risk. |
| F-018 | Minor | section 11.4, u2_dma_cfg.axi_prot, u2_dma_hi, section 18 | FACT: the DMA address registers and u2_dma_hi are plain read-write fields and the only access protection of the CSR is PPROT[1] with i_protect_en (section 11.4). INFERENCE: any APB master that can write the CSR can point the DMA at any address of the AXI fabric. | FACT: thanh ghi địa chỉ DMA và u2_dma_hi là trường đọc-ghi thường và bảo vệ truy cập duy nhất của CSR là PPROT[1] với i_protect_en (mục 11.4). INFERENCE: master APB nào ghi được CSR đều trỏ được DMA tới địa chỉ bất kỳ của AXI fabric. | Add an optional address window check (base and limit registers) that raises dma_err on a violation, or state that the SoC firewall owns it. |

**Score / Điểm:** security_ras = 4

#### 16. Verification quality / Chất lượng kiểm chứng

**EN.** Fifty-nine requirements are traced to 29 tests and 15 properties and covered by 4 coverage groups; no requirement lacks a test. Depth is limited: tests are grouped, there is no interoperability or time-scaling plan, and nothing has been simulated.

**VI.** Năm mươi chín yêu cầu được truy vết tới 29 test và 15 property và 4 nhóm coverage; không yêu cầu nào thiếu test. Độ sâu còn hạn chế: test được gộp, không có kế hoạch interoperability hay scale thời gian, và chưa có gì được mô phỏng.

**Findings**

| ID | Severity | Locator | Statement (EN) | Phát hiện (VI) | Action |
|---|---|---|---|---|---|
| F-026 | Minor | section 15.1, section 2.3, TEST-001 to TEST-029 | FACT: section 15.1 lists an FPGA prototype after the RTL and section 2.3 states that certification is not claimed; TEST-001 to TEST-029 use a bus model. INFERENCE: no test runs a real host or device stack (for example Linux gadget or TinyUSB) or the USB-IF device test sequence. | FACT: mục 15.1 liệt kê FPGA prototype sau RTL và mục 2.3 nói không claim certification; TEST-001 đến TEST-029 dùng bus model. INFERENCE: không test nào chạy stack host hoặc device thật (ví dụ Linux gadget hoặc TinyUSB) hay chuỗi test thiết bị USB-IF. | Add interoperability tests (CDC-ACM, UVC, mass storage with a real stack) and a compliance pre-check plan, with entry and exit criteria. |
| F-028 | Minor | section 15.2 (TEST-007, TEST-009), REQ-FUNC-011, REQ-FUNC-018 | INFERENCE: REQ-FUNC-011 (50 ms reset, 3 160 000 CLK-PHY cycles at 60 MHz), REQ-FUNC-018 (3 ms idle) and REQ-FUNC-019 (5 ms) are exercised by TEST-007 and TEST-009, and the specification has no timer scaling or test-time register to keep regression time short. | INFERENCE: REQ-FUNC-011 (reset 50 ms, khoảng 3 triệu chu kỳ CLK-PHY ở 60 MHz), REQ-FUNC-018 (idle 3 ms) và REQ-FUNC-019 (5 ms) được thực hiện bởi TEST-007 và TEST-009, và spec không có hệ số scale timer hay thanh ghi test-time để giữ thời gian regression ngắn. | Add a verification-only timer scale (parameter or CSR field in test mode) and require that the scaled and unscaled timings are both tested at least once. |
| F-033 | Observation | section 19, inventory summary | FACT: the inventory reports 59 requirements, 29 tests, 15 properties and 0 requirements without a test; section 19 maps each requirement to a module, a test, a method and a configuration. | FACT: inventory báo 59 yêu cầu, 29 test, 15 property và 0 yêu cầu không có test; mục 19 ánh xạ mỗi yêu cầu tới module, test, phương pháp và cấu hình. | None. |

**Score / Điểm:** verification_quality = 4

#### 17. Documentation and traceability / Tài liệu và truy vết

**EN.** Identifiers are stable and the 41 open items are listed in section 20. The standards texts are unofficial copies and the open items have no owner or date.

**VI.** Định danh ổn định và 41 mục mở được liệt kê ở mục 20. Văn bản chuẩn là bản sao không chính thức và mục mở không có owner hay ngày.

**Findings**

| ID | Severity | Locator | Statement (EN) | Phát hiện (VI) | Action |
|---|---|---|---|---|---|
| F-007 | Major | ASM-001, REF-006, REF-007, REF-001 conversion CHECK | FACT: ASM-001 records that UTMI+ 1.0 (nxp.com mirror, 26 pages) and ULPI 1.1 (sparkfun.com mirror) are third-party copies, and the conversion check reported CHECK for every converted document with 114 pages of USB 2.0 differing by more than 5 %. The protocol statements of REQ-IF-001 to REQ-IF-004 and many REQ-FUNC lines cite them. | FACT: ASM-001 ghi UTMI+ 1.0 (bản sao nxp.com, 26 trang) và ULPI 1.1 (bản sao sparkfun.com) là bản bên thứ ba, và kiểm tra chuyển đổi báo CHECK cho mọi tài liệu với 114 trang USB 2.0 lệch hơn 5 %. Các phát biểu giao thức của REQ-IF-001 đến REQ-IF-004 và nhiều REQ-FUNC trích dẫn chúng. | Replace the copies by the official documents, inspect the pages that differ by more than 5 %, and record the result in section 2.1. |
| F-025 | Observation | section 2.1 (references), USB package ECN list | INFERENCE: the package lists ECNs on double isochronous IN, phase-locked SOFs, suspend current and DCR that may affect the high-bandwidth isochronous and suspend requirements; only the LPM ECN is referenced. | INFERENCE: gói liệt kê ECN về double isochronous IN, phase-locked SOF, suspend current và DCR có thể ảnh hưởng yêu cầu isochronous băng thông cao và suspend; chỉ ECN LPM được tham chiếu. | Read the ECNs and record each as applicable or not applicable. |
| F-027 | Minor | REQ-FUNC-015, REQ-FUNC-032, REQ-FUNC-034 to REQ-FUNC-036, section 20 | FACT: REQ-FUNC-015, 032, 034, 035 and 036 cite ASM-014, 021, 022, 023 and 020 as their source and those are open; section 20 has 41 open items in a table without owner or date columns. | FACT: REQ-FUNC-015, 032, 034, 035 và 036 trích ASM-014, 021, 022, 023 và 020 làm nguồn và chúng đang mở; mục 20 có 41 mục mở trong bảng không có cột owner hay ngày. | Add owner and date columns, resolve or label each requirement 'proposed' until its assumption closes. |

**Score / Điểm:** documentation = 3

#### 18. Integration effort and bring-up / Công sức tích hợp và bring-up

**EN.** The integrator must choose a wrapper, supply a PHY, a RAM macro, a pad wrapper and optionally a DMA controller, tie off several ports and tie 19 bank counts. The bring-up flow is in section 11.2.

**VI.** Integrator phải chọn wrapper, cấp PHY, macro RAM, pad wrapper và tùy chọn DMA controller, tie-off nhiều port và gán 19 số bank. Flow bring-up nằm ở mục 11.2.

**Findings**

| ID | Severity | Locator | Statement (EN) | Phát hiện (VI) | Action |
|---|---|---|---|---|---|
| F-030 | Minor | section 6.2 (pad wrapper note), section 7.3, section 14.2 | FACT: the tie-offs (i_ovrcur_n, i_protect_en, i_slverr_en), the pad wrapper for the bidirectional ULPI bus, the four wrappers and the RAM macro wrapper are described in separate sections. INFERENCE: the integrator has to assemble the bring-up order (clock, reset, PHY reset, phy_clk_ok, soft reset) from sections 7 and 11.2. | FACT: tie-off (i_ovrcur_n, i_protect_en, i_slverr_en), pad wrapper cho bus ULPI hai chiều, bốn wrapper và wrapper macro RAM được mô tả ở các mục riêng. INFERENCE: integrator phải tự ghép thứ tự bring-up (clock, reset, PHY reset, phy_clk_ok, soft reset) từ mục 7 và 11.2. | Add one integration table: tie-offs, clock and reset sequence, macro and pad wrappers, and the checks at power-up. |

**Score / Điểm:** integration_effort = 4

#### 19. Market position / Vị thế thị trường

**EN.** The specification is compared with the DWC_otg databook, vendor pages and three SoC manuals. It is competitive in features for a drone application; area, power and software support cannot be compared yet.

**VI.** Spec được so với databook DWC_otg, trang của hãng và ba manual SoC. Về tính năng, spec cạnh tranh được cho ứng dụng drone; diện tích, công suất và hỗ trợ phần mềm chưa so được.

| Product | Source and date | Facts | Comparison with this specification |
|---|---|---|---|
| Synopsys DWC_otg USB 2.0 HS OTG 5.00b | Databook DWC_otg_databook.pdf, July 2024, chapter 3 (user file); retrieved 2026-11-20 | Role modes with HNP, SRP and non-HNP, slave, internal and external DMA, descriptor DMA, dedicated TX FIFO per IN endpoint, LPM (+1.2K gates), HSIC, ADP, battery charger, point-to-point option, up to 15 endpoints and 16 host channels | Ours adds optional split, SG, double buffering; omits HNP, SRP, ADP, HSIC, BC and dedicated FIFOs |
| Synopsys DesignWare USB 2.0 HS OTG controller | synopsys.com/designware-ip/interface-ip/usb/usb-2-0-hs-otg.html, retrieved 2026-11-20 | Dual-role device, 480/12/1.5 Mbps, AHB, UTMI+ Level 3 PHY interface, buffer and descriptor pre-fetching, multiple power domains | Ours is AXI4 and APB4 and has no power-domain support (section 7.4 N/A) |
| Cadence USB 2.0 OTG controller | cadence.com brochure Design IP for USB 2.0 OTG Controller, retrieved 2026-11-20 | 8-bit UTMI+, host and device, AXI interfaces, scatter-gather DMA; LPM is listed for the PHY | Similar AXI and SG offer; ours adds ULPI and 16-bit UTMI+ |
| TI AM335x (Mentor MUSB) | TRM spruh73q, December 2019, section 16.0.4 (downloaded 2026-11-20) | HS/FS device, HS/FS/LS host, 16 TX and 16 RX endpoints, 32 KB FIFO, HNP and SRP, high-bandwidth isochronous, CPPI DMA, RNDIS and CDC modes; LPM and charger detection unsupported | Ours has LPM option and ZLP assistance; no RNDIS/CDC accelerator |
| Espressif ESP32-S3 (DWC2 core) | TRM v1.8, section 32.2, retrieved 2026-11-20 | FS and LS only, HNP and SRP, dynamic FIFO, scatter-gather, buffer DMA and slave modes, 6 extra endpoints, 8 host channels | Ours adds high-speed and more endpoints |
| Raspberry Pi RP2040 | Datasheet section 4.1.1.1, retrieved 2026-11-20 | FS device, host FS and LS, 32 endpoints, double buffering, 15 hardware-polled interrupt endpoints, 4 KB | Ours adopts double buffering and interval polling |

**Findings**

| ID | Severity | Locator | Statement (EN) | Phát hiện (VI) | Action |
|---|---|---|---|---|---|
| F-032 | Observation | section 1.3, REF-011 chapter 3, TI AM335x TRM section 16.0.4, ESP32-S3 TRM section 32.2, RP2040 datasheet section 4.1.1.1 | FACT: compared with the sources of chapter 19, the specification adds an optional LPM and split, scatter-gather and double buffering, and omits HNP, SRP, ADP, battery charging detection, HSIC, a dedicated FIFO per IN endpoint and per-endpoint interrupts. These omissions follow user answers of 2026-11-20 and are recorded in section 20. | FACT: so với các nguồn ở chương 19, spec thêm LPM và split tùy chọn, scatter-gather và double buffering, và bỏ HNP, SRP, ADP, phát hiện bộ sạc, HSIC, FIFO riêng cho từng endpoint IN và ngắt riêng từng endpoint. Các điểm bỏ này theo câu trả lời của người dùng ngày 2026-11-20 và có ghi ở mục 20. | None: keep the omissions recorded. |

**Score / Điểm:** market_position = 3

#### 20. Actions / Hành động

**EN.** Fix in this order: P0 items block integration, P1 items block RTL freeze. **VI.** Sửa theo thứ tự: P0 chặn tích hợp, P1 chặn đóng băng RTL.

| Priority | Action | Owner | Evidence |
|---|---|---|---|
| P0 | Define a held-data CSR crossing and rework CDC-001 to CDC-003 | spec and RTL architect | F-001, F-002, F-014 |
| P0 | Replace unofficial UTMI+, ULPI copies, add AXI4 text, inspect pages that differ | spec owner | F-006, F-007, F-025 |
| P0 | Specify ULPI low power, clock restart, UTMI+ mode table, ID path, split rules | spec owner | F-004, F-005, F-008, F-016, F-019 |
| P1 | Add RAM bandwidth table, turnaround cycle budget, PHY I/O timing and the SDC files | spec owner, SoC | F-003, F-009, F-010, F-011, F-029 |
| P1 | Add area and power proxy table and evaluate shared register banks | spec owner | F-012 |
| P1 | Add driver plan and integration checklist | SW lead, integrator | F-013, F-030 |
| P2 | Close the minor requirement gaps and open-item owners and dates | spec owner | F-020 to F-024, F-027, F-028 |
| P2 | Decide RAM parity and DMA window | product owner | F-017, F-018 |

#### 21. Evidence appendix / Phụ lục bằng chứng

**EN.** Inventory of the reviewed folder (rule R-001), gate result, audit sample and the limits of the review. **VI.** Kiểm kê thư mục được review (R-001), kết quả gate, mẫu kiểm tra và giới hạn của review.

- Folder inventory: ../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md, the CSR workbook VLSIT_USB20_CONTROLLER_CSR.xlsx and csr/regs_usb2.json, figures/ (8 FSM, 1 block diagram, 37 waveform with sources, figures/src), research/reference_ip_log.md, review/. There is no rtl/, verification/, verification/tests/sanity/, sdc/ or sdc/ folder.

- File hashes (sha256, first 16 hex): spec 950c6c3796e82ebc, workbook 0d36ba678f6183af, regs_usb2.json 9eeb47a2b7d9452d.
- Requirements: 59 (FUNC 36, IF 10, CLK 2, RESET 2, PARAM 2, ERR 2, REG 1, PERF 1, RTL 1, VER 1, DFT 1); tests 29; properties 15; open items 41 (ASM, DEP, TBD without owner or date). Source: review/inventory.json.
- Gate: `RESULT: FAIL` (vlsit_review_gate.py metrics): 34 findings, Critical 1, High 12, Medium 16, Low 5; waiver usage 0/10 (budget 10); sampling 32 %; reason: 1 unwaived Critical finding(s): F-001. The gate stays FAIL until F-001 is fixed in the specification; no waiver was granted.

- Audit of the review: 4 of 34 findings sampled by vlsit_review_gate.py sample (F-009, F-003, F-010, F-019): tp 4, fp 0, fn 0 observed; false-positive rate 0 %; false-negative rate 0 % inside the sample (the sample cannot measure issues that were never reported, so the false-negative rate is a lower bound).


| Sampled finding | Severity | Judgement | Basis |
|---|---|---|---|
| sample F-009 | High | tp | PERF-002 (line 4847) states the 20-cycle budget; REF-007 Tables 8 to 10 are not applied in the specification. |
| sample F-003 | High | tp | Line 4668 uses 240 MB/s; section 7.1 gives CLK-PHY 30 MHz for 16-bit UTMI+, so the same traffic needs 100 % of 120 MB/s. |
| sample F-010 | High | tp | Line 5003 shows TBD-007 for the UTMI+ input delay; no number exists. |
| sample F-019 | Medium | tp | Section 7.3 has no stopped-clock rule, S18 (line 4774) does not check phy_clk_ok, and CDC-005 needs CLK-PHY. |

- Not assessed: mapped area and power (no synthesis input); timing closure (no RTL or SDC); ULPI clauses in depth (the converted text was listed, not read); the 650-page USB 2.0 conversion pages that differ by more than 5 %; the RTL, because none exists; the DWC_otg databook outside chapter 3 and the SoC manuals outside their feature lists; AXI4 behavior (no AXI4 text).
- Depth: findings were traced in depth for 11 of 34 findings; the rest are grouped by root cause (rule R-022); ask to go deeper.
- Sources: web search results for Synopsys and Cadence pages retrieved 2026-11-20; documents supplied by the user (DWC_otg databook, USB 2.0 package) and downloaded SoC manuals (soc_manuals folder).

### A2. Specification review 2026-11-20 - dated report

Source: `review/vlsit_spec_2026-11-20.md`, 359 lines, dated 2026-11-20. Original text kept; headings moved down two levels.

Original title: Specification review of USB20_CONTROLLER - 2026-11-20

#### 1. Summary

| Item | Value |
|---|---|
| Design | `USB20_CONTROLLER` |
| Review | Specification review |
| Date | 2026-11-20 |
| Findings | 34 |
| Critical | 1 |
| High | 12 |
| Medium | 16 |
| Low | 5 |
| Waivable | 0 |
| Fixable | 32 |

Gate: `RESULT: FAIL` (vlsit_review_gate.py metrics): 34 findings, Critical 1, High 12, Medium 16, Low 5; waiver usage 0/10 (budget 10); sampling 32 %; reason: 1 unwaived Critical finding(s): F-001. The gate stays FAIL until F-001 is fixed in the specification; no waiver was granted.

Audit: 4 of 34 findings sampled by vlsit_review_gate.py sample (F-009, F-003, F-010, F-019): tp 4, fp 0, fn 0 observed; false-positive rate 0 %; false-negative rate 0 % inside the sample (the sample cannot measure issues that were never reported, so the false-negative rate is a lower bound).

Severity mapping: Blocker is Critical, Major is High, Minor is Medium, Observation is Low. The full bilingual review is REVIEW_USB20_CONTROLLER.md.

#### 2. Findings

Each finding has an assessment, a verdict and, when it can be fixed, the RTL change and the reason it works. The fixes are changes of the specification (HAS) that precede RTL.

##### F-001 No approved crossing structure for the multi-bit endpoint and channel registers

- Severity: `Critical`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:930`
- Assessment: FACT: CDC-001 says the bundled values change only while the core is disabled, but S13, S15 and S17 of section 11.2 write ep_en, ch_en, set_nak, set_d0, stall and port_rst while core_en = 1, and section 11.3 routes the whole u2_epi_*, u2_epo_* and u2_hc_* banks (about 3 800 control flip-flops at the default counts, proxy from regs_usb2.json) through CDC-001 and CDC-003, which are a level synchronizer and a pulse synchronizer. No structure carries a 32-bit field such as u2_epi_dma.addr safely from CLK-BUS to CLK-PHY.
- Verdict: `fix`
- Fix: Define a request and acknowledge handshake per bank entry (data held stable while the toggle crosses), or keep the endpoint and channel registers in CLK-PHY and write them from CLK-BUS through an asynchronous FIFO; update CDC-001 and CDC-003 and the CDC verification.
- Why: A held-data handshake lets a multi-bit value cross while the sender keeps it constant until the receiver acknowledges, so no bit is sampled mid-change; the two-flop synchronizers of the current text are valid only for one-bit levels.

```systemverilog
// toggle handshake, sender side (CLK-BUS); data is held until ack_sync toggles
always_ff @(posedge i_clk_bus or negedge i_rst_n_bus)
  if (!i_rst_n_bus) reg_req_tog <= 1'b0;
  else if (w_wr_pulse && (reg_req_tog == w_ack_tog_sync)) begin
    reg_data    <= w_wdata;   // stable until the next request
    reg_req_tog <= ~reg_req_tog;
  end
```

##### F-002 Hardware-updated counters are read across CLK-PHY to CLK-BUS as levels

- Severity: `High`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:931`
- Assessment: FACT: xsize, pkt_cnt and the DMA address are counted down or advanced by hardware (section 11.3, rwi), and CDC-002 transfers status as synchronized levels. INFERENCE: a software read of a 19-bit counter that changes at packet rate can return a mixed value, and the rule that a software write wins over a hardware load can drop one decrement.
- Verdict: `fix`
- Fix: Snapshot the counters in CLK-PHY and cross them with the same handshake as F-001, and state how a lost load is repeated.
- Why: A snapshot taken while the source is stable gives software one consistent value per read.

##### F-003 The single-port FIFO RAM has no bandwidth margin in the 16-bit UTMI+ configuration

- Severity: `High`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:4668`
- Assessment: INFERENCE: section 10.4 shows 50 % use of 240 MB/s (32 bits at 60 MHz). With PARA_USB2_UTMI_W = 16 the RAM is in CLK-PHY at 30 MHz (section 7.1), so one port gives 120 MB/s while the packet engine needs 60 MB/s and the bus side up to 60 MB/s, which is 100 % use with no margin for arbitration or double buffering.
- Verdict: `fix`
- Fix: Add a bandwidth table per configuration, and either widen the RAM word to 64 bits when UTMI+ is 16 bits, run the RAM on a faster clock, or limit the 16-bit configuration to full-speed traffic.
- Why: A wider word halves the access count per byte, so the same traffic uses about half of the RAM cycles at 30 MHz.

##### F-004 ULPI low power mode, clock restart and resume are not specified

- Severity: `High`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:5205`
- Assessment: FACT: TBD-005 leaves the ULPI low power mode open, section 7.4 says the PHY clock stops in suspend, and the ulpi_if FSM has no low-power, wake or reset state. INFERENCE: without them the link cannot enter suspend or L1 in a ULPI build, nor detect resume while CLK-PHY is stopped.
- Verdict: `fix`
- Fix: Read the low power sections of REF-007 (Figures 46 to 49, Table 15), add the states ENUM_ST_UL_LP and ENUM_ST_UL_WAKE and requirements for the stp and dir sequences and the clock restart wait.
- Why: The ULPI link must drive stp and wait for the PHY clock restart before sending data, so the sequence is part of the interface contract.

##### F-005 The UTMI+ mode signals have no value table per bus state

- Severity: `High`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:802`
- Assessment: FACT: section 6.2 names OpMode, XcvrSelect and TermSelect but gives no table of the values for high-speed, full-speed, low-speed, preamble, chirp and suspend, and REF-006 section 2.1.1.4 requires TXReady during chirp data. The chirp, level 3 preamble and suspend sequences depend on these values.
- Verdict: `fix`
- Fix: Add a table from REF-006 and REF-007 that maps each state of the speed FSMs to XcvrSelect, TermSelect, OpMode, DpPulldown and DmPulldown.
- Why: The table makes the speed and port FSMs implementable without reading the PHY datasheet first.

##### F-006 The AXI4 profile is specified against AXI3 text

- Severity: `High`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:162`
- Assessment: FACT: the only AXI text in md_doc is AXI v1.0 (AXI3 era); ASM-007 limits the profile to INCR bursts of at most 16 beats with no lock, QoS, region or user. INFERENCE: AXI4 behavior (for example awlen of 8 bits and the 4 KB rule wording) cannot be checked against a source.
- Verdict: `fix`
- Fix: Add the AXI4 standard (IHI 0022 Issue H.c) to md_doc and recheck REQ-IF-006 and REQ-IF-007, or state the profile as AXI3-compatible only.
- Why: A requirement is checkable only against a text that was read.

##### F-007 UTMI+ and ULPI statements rest on unofficial copies and unverified conversions

- Severity: `High`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:5178`
- Assessment: FACT: ASM-001 records that UTMI+ 1.0 (nxp.com mirror, 26 pages) and ULPI 1.1 (sparkfun.com mirror) are third-party copies, and the conversion check reported CHECK for every converted document with 114 pages of USB 2.0 differing by more than 5 %. The protocol statements of REQ-IF-001 to REQ-IF-004 and many REQ-FUNC lines cite them.
- Verdict: `fix`
- Fix: Replace the copies by the official documents, inspect the pages that differ by more than 5 %, and record the result in section 2.1.
- Why: An authoritative text removes the risk that a table or a figure was lost in conversion.

##### F-008 Split transactions have a token format but no timing or retry rules

- Severity: `High`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:80`
- Assessment: FACT: REQ-FUNC-017 gives the SPLIT PID and the NYET and ERR handshakes only. It has no rule for the earliest and latest complete-split microframe, no retry count, no handling of isochronous MDATA, and the host_xact FSM has one ENUM_ST_HX_SPLIT state; WF-013 is not to scale.
- Verdict: `fix`
- Fix: Derive requirements from REF-001 sections 11.17 to 11.21 for the start-split and complete-split scheduling, the TT buffering responses and the retry limit, and split ENUM_ST_HX_SPLIT into start and complete states.
- Why: These rules decide whether a full-speed device behind a hub works at all, and software cannot add them.

##### F-009 The 192 bit-time turnaround budget is stated but not derived

- Severity: `High`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:4847`
- Assessment: FACT: PERF-002 gives an internal budget of 20 CLK-PHY cycles for a handshake start within 192 bit times (24 cycles) including the ULPI pipeline. INFERENCE: REF-007 Tables 8 to 10 (PHY pipeline delays, link decision times) are not applied, and the path token decode to first RAM byte to TXValid has no cycle count, so the figure is a claim.
- Verdict: `fix`
- Fix: Add a cycle budget table per response path for UTMI+ 8-bit, UTMI+ 16-bit and ULPI, using the pipeline delays of REF-006 and REF-007.
- Why: A table of stage delays shows whether the 24-cycle limit has margin before RTL exists.

##### F-010 The UTMI+ and ULPI interface timing budgets have no numbers

- Severity: `High`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:5003`
- Assessment: FACT: the rows of section 17.1.2 for the UTMI+ and ULPI pins say TBD-007 and name REF-007 Table 5 as the source to apply. Interface timing is the first path that fails at 60 MHz.
- Verdict: `fix`
- Fix: Transcribe the input and output delay and clock jitter values of REF-007 Table 5 and the UTMI+ timing into the table, and derive the set_input_delay and set_output_delay values.
- Why: The constraints are the contract the integrator closes timing against.

##### F-011 The SDC files named by the specification do not exist

- Severity: `High`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:4994`
- Assessment: FACT: sections 17.1.1 and 17.1.2 name sdc/usb2_clocks.sdc and sdc/usb2_io.sdc as constraint sources, and the folder 023_USB20_Controller has no sdc or constraints directory (folder inventory, appendix).
- Verdict: `fix`
- Fix: Deliver the two SDC files with the specification, or change the text to say that they are produced with the RTL.
- Why: A named but absent file is a finding in itself because the reader cannot check the constraints.

##### F-012 Area and power have no number and no activity assumption

- Severity: `High`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:4844`
- Assessment: FACT: PPA-003 and PPA-004 are goals with no number, and area is deferred to synthesis. proxy: the CSR holds 3 802 control flip-flops at the default counts (9 endpoint, 8 channel, 4 DMA entries) and 6 868 at the maximum counts (regs_usb2.json, rw, rwi and w1c bits) plus a 4 KB RAM; the host channel registers duplicate the device endpoint registers, whereas REF-011 table 3-4 reuses the device registers as host registers to save area.
- Verdict: `fix`
- Fix: Record the proxy table (flip-flops, RAM bits, wide muxes) per configuration with its assumptions, state a power activity assumption, and evaluate sharing the device and host register banks.
- Why: A labelled proxy lets the integrator size the block before synthesis.

##### F-013 The register model is custom, so no existing USB driver runs on it

- Severity: `High`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:4688`
- Assessment: FACT: the CSR is a new 44-register map (REF-005); REF-011 is only a design reference. INFERENCE: Linux gadget and host stacks, TinyUSB and vendor HALs expect a known controller register model, so the firmware team must write and verify a driver, which the specification does not budget or describe.
- Verdict: `fix`
- Fix: Add a software integration section: driver scope, a register-level state-machine reference for EP0, a statement of compatibility, and an option to provide a compatibility view of a known controller.
- Why: A driver plan turns a hidden firmware cost into a scheduled one.

##### F-014 The rule for a lost rwi load is stated but not defined per field

- Severity: `Medium`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:4801`
- Assessment: FACT: section 11.3 says the IP repeats a lost load, 'a count-down update is re-applied in the next cycle'. INFERENCE: the repeated value depends on whether software wrote xsize or the hardware had counted, and the text does not say which wins.
- Verdict: `fix`
- Fix: Define per rwi field who wins and how the hardware reapplies, and add an assertion.
- Why: An explicit rule is needed for the verification to check.

##### F-015 The over-current requirement gives one latency for two outputs in different clock domains

- Severity: `Medium`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:202`
- Assessment: FACT: REQ-FUNC-034 says o_vbus_pwr_en and o_utmi_drvvbus drop within 2 CLK-BUS cycles, but o_utmi_drvvbus is a CLK-PHY output reached through CDC-001 (WF-035 shows it later) and CLK-PHY can be stopped in suspend. ULPI has no DrvVbus pin.
- Verdict: `fix`
- Fix: Split the requirement: o_vbus_pwr_en within 2 CLK-BUS cycles, o_utmi_drvvbus within a stated number of CLK-PHY cycles or at the next clock restart, and a ULPI OTG control register write for ULPI builds.
- Why: Only the CLK-BUS output has a guaranteed latency; the other path must be stated separately.

##### F-016 The ID source of the dual-role port is not stated for ULPI builds

- Severity: `Medium`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:72`
- Assessment: INFERENCE: the ULPI port list has no ID pin and the UTMI+ port list has i_utmi_iddig, so in a ULPI build the ID indication must come from the PHY status byte and the ID pull-up from a PHY register write; REQ-FUNC-023 and S05 do not say which register or bit.
- Verdict: `fix`
- Fix: State the ULPI register and RX CMD field for ID, and add the PHY register writes to the initialization flow.
- Why: Role selection in a ULPI build depends on this register access.

##### F-017 The soft-error statement for the FIFO RAM is not correct

- Severity: `Medium`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:5053`
- Assessment: INFERENCE: section 18 says a RAM soft error is detected by the CRC of the next packet on the wire side. The CRC16 is generated over the bytes read from the RAM at transmit time, so a flipped bit produces a valid CRC and is not detected; a receive-side flip happens after the CRC check.
- Verdict: `fix`
- Fix: Correct the statement and decide TBD-010: add one parity bit per RAM word with an error flag and a fail-safe response for the drone product, or document the residual risk.
- Why: A parity bit detects a single flip at read time, before the CRC is generated.

```systemverilog
// 33-bit RAM word: parity written with the data and checked on read
assign w_par_wr = ^w_wdata;
assign w_par_err = (^w_rdata_full[31:0]) ^ w_rdata_full[32];
```

##### F-018 DMA addresses are unrestricted software values

- Severity: `Medium`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:4803`
- Assessment: FACT: the DMA address registers and u2_dma_hi are plain read-write fields and the only access protection of the CSR is PPROT[1] with i_protect_en (section 11.4). INFERENCE: any APB master that can write the CSR can point the DMA at any address of the AXI fabric.
- Verdict: `fix`
- Fix: Add an optional address window check (base and limit registers) that raises dma_err on a violation, or state that the SoC firewall owns it.
- Why: A window check contains a faulty descriptor before it reaches memory.

##### F-019 Reset behavior with a stopped CLK-PHY is not stated

- Severity: `Medium`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:937`
- Assessment: FACT: section 7.3 gives reset sequencing for running clocks, but the PHY may stop CLK-PHY in ULPI low power mode (section 7.1) and the soft-reset pulse crosses through CDC-005 into CLK-PHY. INFERENCE: with the clock stopped a soft reset never completes, and S18 does not check phy_clk_ok.
- Verdict: `fix`
- Fix: State the stopped-clock behavior of i_rst_n_phy and the soft reset, require phy_clk_ok = 1 in S18, and add a timeout flag.
- Why: The software then never waits for a reset that cannot finish.

##### F-020 Illegal parameters are undefined and the CSR bank counts are 19 separate parameters

- Severity: `Medium`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:219`
- Assessment: FACT: REQ-PARAM-001 and ASM-011 leave illegal values undefined, and section 11.1 requires the integrator to tie each generated PARA_U2_xx_COUNT (19 banks) to PARA_USB2_NUM_EP, NUM_HC or NUM_DMA_CH. INFERENCE: a mismatch between a bank count and the engines produces silent address or endpoint errors.
- Verdict: `fix`
- Fix: Derive all bank counts inside the core from three parameters and add a synthesizable-neutral elaboration check module reported by lint.
- Why: One source for each count removes the mismatch.

##### F-021 The minimum FIFO depth rule does not cover high-bandwidth and double buffering

- Severity: `Medium`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:962`
- Assessment: INFERENCE: the rule requires only one maximum packet (256 words), while high-bandwidth isochronous is always present (ASM-005) with up to three 1 024-byte transactions per microframe (768 words) and dbuf doubles each region; CFG-MIN uses 256 words.
- Verdict: `fix`
- Fix: Define the minimum region size as a function of endpoint type, mult and dbuf, and make the check part of REQ-PARAM-001.
- Why: The check then rejects a configuration that cannot hold its traffic.

##### F-022 Host scheduling cites an open assumption and omits the periodic bandwidth limits

- Severity: `Medium`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:183`
- Assessment: FACT: REQ-FUNC-015 has ASM-014 (open) as its source; REF-001 section 5.7.4 limits periodic transfers to 80 % of a high-speed microframe and 90 % of a full-speed or low-speed frame. The requirement does not state the limits or an admission check.
- Verdict: `fix`
- Fix: Add the limits as requirements, with a software-visible refusal or flag when a channel set exceeds them, and close ASM-014.
- Why: The limits come from the standard and bound what the scheduler may accept.

##### F-023 The time-out requirement has no number

- Severity: `Medium`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:193`
- Assessment: FACT: REQ-FUNC-025 refers to the bus turn-around time and gives no value in bit times, while REF-001 section 8.7.2 defines the timer start and stop events.
- Verdict: `fix`
- Fix: Add the worst-case turn-around values per speed from REF-001 sections 7.1.18 and 7.1.19.
- Why: A number makes the timer testable.

##### F-024 Test mode entry and exit commands are not specified

- Severity: `Medium`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:82`
- Assessment: FACT: REQ-FUNC-022 lists the four test modes and the pattern; ASM-017 leaves the entry through SetFeature(TEST_MODE) open. FACT: the user's USB package contains an ECN on the TEST_MODE selector values that the specification does not cite.
- Verdict: `fix`
- Fix: Convert the ECN, add the selector values and the exit action to REQ-FUNC-022, and close ASM-017.
- Why: Compliance testing relies on the exact selector values.

##### F-025 Other ECNs of the USB 2.0 package are not cited

- Severity: `Low`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:138`
- Assessment: INFERENCE: the package lists ECNs on double isochronous IN, phase-locked SOFs, suspend current and DCR that may affect the high-bandwidth isochronous and suspend requirements; only the LPM ECN is referenced.
- Verdict: `fix`
- Fix: Read the ECNs and record each as applicable or not applicable.
- Why: A short applicability table closes the question.

##### F-026 The plan has no interoperability or compliance test with real stacks

- Severity: `Medium`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:4902`
- Assessment: FACT: section 15.1 lists an FPGA prototype after the RTL and section 2.3 states that certification is not claimed; TEST-001 to TEST-029 use a bus model. INFERENCE: no test runs a real host or device stack (for example Linux gadget or TinyUSB) or the USB-IF device test sequence.
- Verdict: `fix`
- Fix: Add interoperability tests (CDC-ACM, UVC, mass storage with a real stack) and a compliance pre-check plan, with entry and exit criteria.
- Why: Real stacks exercise orderings that a hand-written bus model does not.

##### F-027 Several requirements take their source from open assumptions, and the open items have no owner or date

- Severity: `Medium`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:5171`
- Assessment: FACT: REQ-FUNC-015, 032, 034, 035 and 036 cite ASM-014, 021, 022, 023 and 020 as their source and those are open; section 20 has 41 open items in a table without owner or date columns.
- Verdict: `fix`
- Fix: Add owner and date columns, resolve or label each requirement 'proposed' until its assumption closes.
- Why: An age and an owner make the open list manageable.

##### F-028 Millisecond timings have no simulation time scaling

- Severity: `Medium`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:4916`
- Assessment: INFERENCE: REQ-FUNC-011 (50 ms reset, 3 160 000 CLK-PHY cycles at 60 MHz), REQ-FUNC-018 (3 ms idle) and REQ-FUNC-019 (5 ms) are exercised by TEST-007 and TEST-009, and the specification has no timer scaling or test-time register to keep regression time short.
- Verdict: `fix`
- Fix: Add a verification-only timer scale (parameter or CSR field in test mode) and require that the scaled and unscaled timings are both tested at least once.
- Why: Scaling keeps the regression short while the unscaled run proves the real value.

##### F-029 No critical-path statement for the 60 MHz domain

- Severity: `Medium`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:4889`
- Assessment: FACT: section 14.3 leaves the frontend, libraries and corners to the RTL stage, and section 13 gives the CLK-PHY target of 60 MHz without naming a path. INFERENCE: the CRC16 update per byte, the RAM arbitration with the 20-cycle budget and the token decode are the likely critical paths and no pipeline split is stated.
- Verdict: `fix`
- Fix: List the expected critical paths with a pipeline stage count each, and require a synthesis run of one reference configuration before RTL sign-off.
- Why: A named path and a stage count make the 60 MHz target checkable.

##### F-030 The specification has no integration checklist

- Severity: `Medium`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:766`
- Assessment: FACT: the tie-offs (i_ovrcur_n, i_protect_en, i_slverr_en), the pad wrapper for the bidirectional ULPI bus, the four wrappers and the RAM macro wrapper are described in separate sections. INFERENCE: the integrator has to assemble the bring-up order (clock, reset, PHY reset, phy_clk_ok, soft reset) from sections 7 and 11.2.
- Verdict: `fix`
- Fix: Add one integration table: tie-offs, clock and reset sequence, macro and pad wrappers, and the checks at power-up.
- Why: One table is the checklist the SoC team signs.

##### F-031 DFT ports and RAM test position are deferred to the SoC flow

- Severity: `Low`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:4971`
- Assessment: FACT: section 16 defers the scan ports to TBD-009 and the RAM bypass and MBIST to the SoC memory flow, with CLK-PHY stopped by the PHY replaced by the scan clock.
- Verdict: `fix`
- Fix: Name the scan clock mux ownership and the RAM bypass wrapper requirement before RTL.
- Why: The two decisions change the clock and RAM wrappers.

##### F-032 Feature set is close to the DWC_otg and the reference SoCs, with deliberate omissions

- Severity: `Low`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:66`
- Assessment: FACT: compared with the sources of chapter 19, the specification adds an optional LPM and split, scatter-gather and double buffering, and omits HNP, SRP, ADP, battery charging detection, HSIC, a dedicated FIFO per IN endpoint and per-endpoint interrupts. These omissions follow user answers of 2026-11-20 and are recorded in section 20.
- Verdict: `none`

##### F-033 Every requirement has a test

- Severity: `Low`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:5057`
- Assessment: FACT: the inventory reports 59 requirements, 29 tests, 15 properties and 0 requirements without a test; section 19 maps each requirement to a module, a test, a method and a configuration.
- Verdict: `none`

##### F-034 The application numbers are the author's proposals

- Severity: `Low`
- Evidence: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:94`
- Assessment: FACT: section 1.4 gives a measurable need per feature, and ASM-006 records that the drone values (MAVLink 921 600 baud, 6 endpoints, MJPEG 720p30) are proposals that the user has not confirmed.
- Verdict: `fix`
- Fix: Confirm the values with the product owner and mark them 'confirmed' with a date.
- Why: The sizing of endpoints, channels and FIFO depends on them.

#### 3. Actions

| Action | Owner | Blocks sign-off |
|---|---|---|
| Define a held-data CSR crossing (F-001, F-002) | architect | yes |
| Official UTMI+, ULPI, AXI4 texts and the mode tables (F-004 to F-008) | spec owner | yes |
| RAM bandwidth, turnaround budget, PHY timing and SDC files (F-003, F-009 to F-011) | spec owner, SoC | RTL freeze |
| Software and integration plans (F-013, F-030) | SW lead | integration |

#### 4. Limits

- No synthesis, simulation or RTL exists, so area, power and timing closure were not assessed.
- ULPI clauses were not read in depth; AXI4 text is absent; the USB 2.0 conversion was not inspected page by page.
- Findings were traced in depth for 11 of 34; the others are grouped by root cause and can be traced further on request.

### A3. Specification review 2026-11-22 - full bilingual review

Source: `review/REVIEW_USB20_CONTROLLER_2026-11-22.md`, 256 lines, dated 2026-11-22. Original text kept; headings moved down two levels.

Original title: USB 2.0 Controller specification review / Đánh giá đặc tả USB 2.0 Controller

| Field / Trường | Value / Giá trị |
|---|---|
| Design | USB 2.0 Controller |
| Specification | [VLSIT_USB20_CONTROLLER_HDS.md](../spec/VLSIT_USB20_CONTROLLER_HDS.md), Draft 0.1 |
| Review date | 2026-11-22 |
| Source basis | Workspace contents over Git base `95a85f5`, including local HDS and RTL changes |
| Score and verdict | 2.10 / 5 · Conditional |
| Release gate | **FAIL** · 3 unwaived Blockers, 0 waivers |

#### 1. Executive summary / Tóm tắt

**EN.** FACT — The design defines a configurable Universal Serial Bus (USB) 2.0 controller for a camera host and companion device. It includes Advanced Peripheral Bus (APB4) control, Advanced eXtensible Interface (AXI4) Direct Memory Access (DMA), and selectable PHY transports. INFERENCE — Continue engineering and prototype work. Integration approval depends on resolving the stale Control and Status Register (CSR) update path, binding the clock crossing constraints, and defining the restricted AXI4 Subordinate interface. Close those items before expanding the workload matrix. The retained test report records remaining coverage and interoperability gaps.

**VI.** FACT — Thiết kế là USB 2.0 Controller cấu hình được cho Host camera và Device companion, có APB4, AXI4 DMA và chọn giao diện PHY. INFERENCE — Có thể tiếp tục làm prototype. Cổng tích hợp chưa đạt vì đường cập nhật CSR cũ, constraint crossing chưa bind đúng và hợp đồng AXI4 Subordinate chưa chốt. Ưu tiên ba mục này trước khi mở rộng ma trận workload.

FACT — Scope derives from HDS §§1–20. It covers host/device protocol and PHY interoperability, APB4 and both AXI roles, reset and crossings, buffering and throughput, DMA/software, Application-Specific Integrated Circuit (ASIC) implementation and Design for Test (DFT), and verification evidence. A single current root HDS was identified. The older `rtl_gen/backup` HDS is historical.

#### 2. Scorecard / Bảng điểm

**EN.** INFERENCE — Clock, reset and Clock-Domain Crossing (CDC) and Synopsys Design Constraints (SDC) are the lowest scoring areas. Interface Blocker F-003 applies to the claimed integration profile even though restricted AXI traffic has been exercised.

**VI.** INFERENCE — Clock/reset/CDC và SDC có điểm thấp nhất. F-003 chặn profile tích hợp dù đã mô phỏng traffic AXI trong phạm vi hẹp.

[Sourced scores and weighted result](reference/2026-11-22/scorecard.md).

#### 3. Application fit / Phù hợp ứng dụng

**EN.** INFERENCE — Drone product operating point is still a proposal. Score 3/5.

**VI.** INFERENCE — Operating point của sản phẩm drone còn ở mức đề xuất. Điểm 3/5.

| ID | Severity | Locator | Evidence and assessment (EN) | Bằng chứng và đánh giá (VI) | Verdict and action |
|---|---|---|---|---|---|
| F-014 | Major | §1.2–1.4 FEAT-012/016/021, §13 PERF-001 | INFERENCE — **Drone product operating point is still a proposal.** Host camera and Device companion use cases fit the proposed partition. Camera resolution, format, compression, frame-loss tolerance and AXI service assumptions require a product owner. A power-triggered loss of the camera link also needs defined system impact. | INFERENCE — **Operating point của sản phẩm drone còn ở mức đề xuất.** Cấu hình phù hợp hướng camera Host và companion Device. Cần chủ sản phẩm chốt resolution, format, nén, frame loss, điều kiện AXI và tác động khi mất link. | fix · Select a first release configuration and quantify camera traffic, acceptable dropped frames, CPU servicing load and over-current recovery. |

#### 4. Features / Tính năng

**EN.** INFERENCE — Double buffering has incompatible software contracts. Score 2/5.

**VI.** INFERENCE — Double buffering có hai hợp đồng software mâu thuẫn. Điểm 2/5.

| ID | Severity | Locator | Evidence and assessment (EN) | Bằng chứng và đánh giá (VI) | Verdict and action |
|---|---|---|---|---|---|
| F-004 | Major | §3 REQ-FUNC-029, §8, §10.4, §15.2 TEST-023, §20 DEC-040 | FACT — **Double buffering has incompatible software contracts.** REQ-FUNC-029 and TEST-023 require an enable-controlled two-buffer swap and buf_cur. DEC-040 documents ordinary ring capacity and informational fields with no dedicated swap. A driver following either description can make a different ownership decision. | FACT — **Double buffering có hai hợp đồng software mâu thuẫn.** REQ-FUNC-029 và TEST-023 yêu cầu đổi hai buffer và cập nhật buf_cur. DEC-040 mô tả ring FIFO và các field mang tính thông tin. Driver có thể hiểu sai quyền sở hữu buffer. | fix · Make ring queue overlap the single contract or implement the explicitly controlled feature. For the ring contract, define packet enqueue, dequeue and credits and mark each legacy field reserved or informational in the workbook. |

#### 5. Functions and cycle behaviour / Hành vi theo chu kỳ

**EN.** INFERENCE — SOF phase cannot be guaranteed when its clock stops. Score 2/5.

**VI.** INFERENCE — Không bảo đảm pha SOF khi clock của bộ đếm dừng. Điểm 2/5.

| ID | Severity | Locator | Evidence and assessment (EN) | Bằng chứng và đánh giá (VI) | Verdict and action |
|---|---|---|---|---|---|
| F-005 | Major | §3 REQ-FUNC-037, §7.4, §15.2 TEST-034 | INFERENCE — **SOF phase cannot be guaranteed when its clock stops.** The HDS requires the Start of Frame (SOF) timebase to continue across host suspend/L1. It also permits PHY clock stop without stating a host exception. The RTL timer uses i_clk_phy. A legal stopped-clock scenario under the written contract cannot advance it. | INFERENCE — **Không bảo đảm pha SOF khi clock của bộ đếm dừng.** HDS yêu cầu timebase SOF chạy xuyên suspend/L1 của Host và cho phép dừng CLK-PHY mà chưa nêu ngoại lệ Host. RTL đếm theo i_clk_phy, nên không thể tiến khi clock dừng. | fix · Separate the free-running timebase from transmit eligibility. Keep an appropriate Host PHY clock running or move the phase to an always-on timebase with a defined resynchronization tolerance. |
| F-019 | Major | §12 ERR-003/005, §20 DEC-043/046 | INFERENCE — **Host data phase has no independent completion watchdog.** The response-start timeout is disabled once reception starts. Current next-state branches depend on packet end or a decoded handshake. If a PHY supplies a persistent active indication without a terminator, no bounded return to scheduling is established. This is a recovery issue distinct from the hub end-of-frame rule. | INFERENCE — **Host thiếu watchdog độc lập cho data phase.** Timeout chờ bắt đầu phản hồi dừng sau khi nhận dữ liệu. Nếu PHY giữ active mãi thì chưa có đường quay lại scheduler có giới hạn. Đây là vấn đề recovery riêng với yêu cầu hub. | fix · Add a separate receive-duration watchdog derived from speed, packet size and PHY tolerance. On expiry halt the affected channel, discard uncommitted rows and expose sticky diagnostics. |

#### 6. Interfaces and protocol / Giao diện và giao thức

**EN.** INFERENCE — AXI3 reference cannot establish the AXI4 subordinate contract. Score 2/5.

**VI.** INFERENCE — Tham chiếu AXI3 chưa đủ để chốt AXI4 Subordinate. Điểm 2/5.

| ID | Severity | Locator | Evidence and assessment (EN) | Bằng chứng và đánh giá (VI) | Verdict and action |
|---|---|---|---|---|---|
| F-003 | Blocker | §2.1–2.3 REF-010, §6.2–6.3 REQ-IF-006/007 | FACT — **AXI3 reference cannot establish the AXI4 subordinate contract.** The HDS calls both interfaces AXI4 while citing AXI3 as its normative text. A Manager can limit what it issues to 16-beat INCR bursts. An interconnect can present valid AXI4 requests outside the FIFO window profile, so the Subordinate boundary needs a supported traffic contract and complete beat/response semantics. | FACT — **Tham chiếu AXI3 chưa đủ để chốt AXI4 Subordinate.** HDS gọi hai cổng là AXI4 nhưng dùng AXI3 làm chuẩn. Manager có thể giới hạn burst do mình phát. Subordinate cần quy định rõ traffic do fabric đưa tới, cách xử lý số beat và response ngoài profile FIFO. | fix · Pin Arm IHI 0022H AXI4 clauses. Declare the integration profile, excluded attributes, fabric restrictions and defined response/side-effect policy for unsupported legal requests. Add RTL support or integration restrictions where necessary. |

| Interface and source | HDS locus | Assessment |
|---|---|---|
| [USB 2.0 Rev. 2.0 and ECNs](https://www.usb.org/document-library/usb-20-specification), §5.9.2 and §7.1.18.2 | §3 REQ-FUNC-006/009/014, §13 | FACT — HS turnaround at the connector and high bandwidth isochronous PID sequencing are specified. INFERENCE — contract aligned in scope. PHY delay and combinations of pipeline options still require measured validation. |
| [USB 2.0 bundle](https://www.usb.org/document-library/usb-20-specification), LPM ECN §§2.2.2, 4.1.1 | §3 REQ-FUNC-021, §20 DEC-016/TBD-014 | FACT — HDS defines the LPM token and initial outcomes. INFERENCE — retry for a corrupted/lost handshake within TL1TokenRetry and the detailed timing table are not fully stated in the requirement. Keep LPM qualification open. |
| USB 2.0 Phase-locked SOFs ECN, HDS-selected 2024-09-27 bundle | §3 REQ-FUNC-037, §7.4, TEST-034 | FACT — the HDS declares the ECN applicable. INFERENCE — the requirement and the allowed stopped-clock scenario cannot both be guaranteed by the documented PHY timer. Clause-by-clause comparison for this ECN remains open. |
| UTMI+ 1.0 §2.1.1.5, UTMI 1.05 §6.4, REF-006 local conversions | §6.2–6.3, §13 PERF-002 | FACT — the specified transport is 8/16-bit UTMI+ with mode and turnaround requirements. INFERENCE — PHY-specific electrical timing remains unsupported by the evidence. |
| ULPI 1.1 §§3.9.1–3.9.3 and Tables 5/10, REF-007 local conversion | REQ-IF-003/011, §17.1.2 | FACT — the HDS specifies PHY-clock mode and low-power operation. INFERENCE — digital profile is stated. Timing-table conversion and real PHY trace remain open. |
| Arm [IHI 0024D](https://developer.arm.com/documentation/ihi0024/d/) §§3.1–3.4, 4.1, Appendix A, APB4 signal set | REQ-IF-005, §11.4, DEC-030 | FACT — PSTRB masking and access phase are specified. INFERENCE — documented behavior aligns with selected clauses. Prove sparse-write side effects through CSR crossing and PREADY/PSLVERR at completion. |
| Arm [IHI 0022H](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/IHI0022H_amba_axi_protocol_spec.pdf), §§A3.2–A3.4.1 | REQ-IF-006/007, §2.3 REF-010 | FACT — V/R rules and the 4 KiB boundary apply. AXI4 INCR supports a wider length range than AXI3. INFERENCE — correct the normative reference and scope qualification to a defined restricted Subordinate profile (F-003). |
| On-The-Go and Embedded Host Supplement Rev. 2.0 v1.1a, REF-002 | §2.1 and §2.3 | FACT — the HDS excludes HNP, SRP and ADP and describes ID-based role selection. INFERENCE — full OTG conformance remains unsupported by this restricted profile and the supplied evidence. |

**VI.** FACT — HDS có hợp đồng UTMI+/ULPI, APB4 và AXI, cùng cơ chế High-Speed turnaround. INFERENCE — Hợp đồng AXI4 Subordinate, LPM retry và timing PHY cần bằng chứng bổ sung. USB-IF đánh giá functional, electrical và interoperability trên sản phẩm với PHY thực. [USB-IF USB 2.0 compliance program](https://www.usb.org/usb2).

#### 7. Clock, reset and CDC / Clock, reset và CDC

**EN.** INFERENCE — CSR stale update protection missing. Score 1/5.

**VI.** INFERENCE — Thiếu cơ chế chặn cập nhật CSR cũ. Điểm 1/5.

| ID | Severity | Locator | Evidence and assessment (EN) | Bằng chứng và đánh giá (VI) | Verdict and action |
|---|---|---|---|---|---|
| F-001 | Blocker | §7.2 CDC-002, §11.3 REQ-REG-003 | FACT — **CSR stale update protection missing.** The HDS requires a per-register generation comparison. The return entry carries a scanner sequence that increments on update pushes. The receive interface discards its tag and the load path decodes enable, kind and slot only. INFERENCE — An earlier hardware update can overwrite a later software value or clear a newly issued command. | FACT — **Thiếu cơ chế chặn cập nhật CSR cũ.** HDS yêu cầu so sánh generation theo thanh ghi. Entry trả về mang sequence của scanner và đường load chỉ dùng enable, kind, slot. INFERENCE — Update cũ có thể ghi đè giá trị software mới hoặc xóa command vừa phát. | fix · Transport the accepted software generation per slot to the PHY and echo it on returned updates. Compare at conditional load, define simultaneous writes and W1C events separately, and prevent tag reuse until stale entries are impossible. |
| F-020 | Major | §7.2 CDC-001, §11.3 REQ-REG-002 | FACT — **Command credit Gray value crosses from a combinational encoder.** The command credit pop count is registered in CLK-PHY, converted combinationally to Gray and then synchronized. INFERENCE — Skew from simultaneously switching binary bits can glitch the encoded Gray vector. The FIFO full check adds protection against overfill while software-visible credits can still be disturbed. | FACT — **Gray của bộ đếm credit đi qua encoder tổ hợp.** Pop count được chốt trong CLK-PHY rồi mã hóa Gray tổ hợp trước synchronizer. INFERENCE — Các bit binary đổi cùng cạnh có thể tạo glitch. Cờ full chặn overfill nhưng giá trị credit software vẫn có thể bị nhiễu. | fix · Register Gray from the next binary value in CLK-PHY and constrain the registered crossing. Recheck credit behavior across independent clock ratios and soft reset. |

#### 8. Parameters and data / Tham số và dữ liệu

**EN.** INFERENCE — RAM organization and legal width combinations conflict. Score 2/5 and 3/5.

**VI.** INFERENCE — Tổ chức RAM và tổ hợp width hợp lệ chưa đồng nhất. Điểm 2/5 và 3/5.

| ID | Severity | Locator | Evidence and assessment (EN) | Bằng chứng và đánh giá (VI) | Verdict and action |
|---|---|---|---|---|---|
| F-007 | Major | §8, §10.4–10.5, §17.2, §20 DEC-006/010/041 | FACT — **RAM organization and legal width combinations conflict.** Sections 10.4, 10.5 and 17.2 require a single-port RAM, while DEC-006 selects 1W1R by default with single port optional. The independent AXI width rows do not expose the UTMI-to-AXI coupling in DEC-010. A separately valid width choice can yield an unsupported configuration. | FACT — **Tổ chức RAM và tổ hợp width hợp lệ chưa đồng nhất.** Mục 10.4, 10.5, 17.2 quy định RAM 1 port, DEC-006 chọn 1W1R mặc định. Bảng AXI width chưa phản ánh quan hệ cố định với UTMI width ở DEC-010. | fix · Publish one legal matrix including RAM ports, word units, clock, width coupling and profile parameters. Derive guards and memory manifests from that matrix. |
| F-017 | Major | §8, §9, §10.5 | FACT — **FIFO capacity alternates between 32-bit words and physical rows.** The parameter table says depth in 32-bit words while MEM-001 multiplies the depth by a 32- or 64-bit physical row width. The same numeric depth can mean 4 KiB or 8 KiB at 1024 depending on the interpretation. The workbook and driver need the same unit for region and threshold fields. | FACT — **Dung lượng FIFO đang dùng lẫn word 32 bit và row vật lý.** Bảng parameter dùng đơn vị word 32 bit, MEM-001 nhân với row 32/64 bit. Depth 1024 có thể được hiểu là 4 KiB hoặc 8 KiB. Workbook và driver cần thống nhất đơn vị. | fix · Publish the exact unit of each pointer, length, credit and threshold, and rounding rules for tail bytes and 64-bit packing. Derive legal region ends from physical depth. |
| F-021 | Major | §8 PARA_USB2_NUM_DMA_CH, §6.3 REQ-IF-007/009 | FACT — **The 16-channel AXI window build rejects every request.** The HDS permits 1 to 16 DMA channels. Both address checks compare a four-bit channel index with PARA_USB2_NUM_DMA_CH[3:0]. At 16 the sliced count becomes zero, so no channel is accepted for AXI reads or writes. | FACT — **Cấu hình 16 kênh AXI window từ chối mọi request.** HDS cho phép 1–16 kênh. Hai phép so sánh đọc/ghi cắt số lượng còn 4 bit. Giá trị 16 thành 0 nên mọi channel bị từ chối. | fix · Compare zero-extended channel indices against the full parameter and guard map indexing using the same bound. Enforce the legal channel range in the configuration check. |

#### 9. ASIC feasibility / Khả thi ASIC

**EN.** INFERENCE — FreePDK45 estimate leaves macro and timing implementation open. Score 2/5.

**VI.** INFERENCE — Ước tính FreePDK45 chưa chốt macro và timing thực tế. Điểm 2/5.

| ID | Severity | Locator | Evidence and assessment (EN) | Bằng chứng và đánh giá (VI) | Verdict and action |
|---|---|---|---|---|---|
| F-011 | Major | §10.5 MEM-001, §14.3, §17.2, §20 DEC-034/035 | INFERENCE — **FreePDK45 estimate leaves macro and timing implementation open.** The existing typical-corner mapping is useful for logic sizing. The report excludes FIFO RAM, interconnect load, clock tree and I/O budgets. It leaves memory latency/collision behavior and product setup/hold feasibility open. | INFERENCE — **Ước tính FreePDK45 chưa chốt macro và timing thực tế.** Mapping typical corner dùng để ước tính logic. Báo cáo loại RAM FIFO, tải dây, clock tree và I/O. Cần chốt hành vi macro và setup/hold của sản phẩm. | fix · Qualify the actual SRAM model and macro views for selected widths, ports and collision behavior. Run target multi-corner static timing with I/O, reset recovery/removal and applicable clock modes. |

#### 10. SDC and timing / SDC và timing

**EN.** INFERENCE — CDC constraints do not identify the actual Gray endpoints. Score 1/5.

**VI.** INFERENCE — SDC chưa trỏ đúng các điểm đầu cuối Gray. Điểm 1/5.

| ID | Severity | Locator | Evidence and assessment (EN) | Bằng chứng và đánh giá (VI) | Verdict and action |
|---|---|---|---|---|---|
| F-002 | Blocker | §7.2 CDC-001/002/004/007, §17.1.3 EXC-001/002 | FACT — **CDC constraints do not identify the actual Gray endpoints.** Pointer selectors use gray_ptr and gray_sync patterns while the reused FIFO uses reg_rgray and u_sync_wr_gray. The clock group cuts both directions and the ULPI input exception needs to remain scoped to its asynchronous receivers. INFERENCE — STA may report clean timing while intended Gray constraints have no effective endpoints. | FACT — **SDC chưa trỏ đúng các điểm đầu cuối Gray.** Pattern gray_ptr/gray_sync không khớp tên RTL được truy vết. Clock group cắt hai chiều và ULPI vẫn có đường nhận đồng bộ. INFERENCE — Báo cáo STA có thể sạch trong khi constraint Gray không hữu hiệu. | fix · Bind actual registered launch Q and first synchronizer D pins, assert nonzero counts and expected bit widths, and use target-tool exception precedence and skew reporting. Keep functional ULPI pin timing active. |

#### 11. Area and power / Diện tích và công suất

**EN.** INFERENCE — Storage and mapped logic are available but product power is open. Score 3/5.

**VI.** INFERENCE — Có số storage và mapped logic, công suất sản phẩm còn mở. Điểm 3/5.

| ID | Severity | Locator | Evidence and assessment (EN) | Bằng chứng và đánh giá (VI) | Verdict and action |
|---|---|---|---|---|---|
| F-012 | Minor | §13 area/power, §20 DEC-034 | FACT — **Storage and mapped logic are available but product power is open.** At depth 1024, parity-enabled storage is 33,792 bits at 32-bit rows or 66,560 bits at 64-bit rows, assuming depth counts physical rows per MEM-001. Typical FreePDK45 logic mapping is 119,263 µm² for TOP-MIN-OPT0 and 315,036 µm² for TOP-DUAL-OPT0 excluding FIFO RAM. The HDS gives activity assumptions without a measured power budget. | FACT — **Có số storage và mapped logic, công suất sản phẩm còn mở.** Ở 1024 row, storage có parity là 33.792 hoặc 66.560 bit, giả sử depth tính theo row vật lý. Mapping typical FreePDK45 cho hai cấu hình là 119.263 và 315.036 µm², chưa tính RAM. HDS còn thiếu power budget đã đo. | fix · State the physical row unit and collect switching activity for sustained video, bulk, idle and suspend and include PHY, SRAM and clock tree in the budget. |

#### 12. Performance and throughput / Hiệu năng và thông lượng

**EN.** INFERENCE — Throughput has a no-stall premise and no product margin. Score 2/5.

**VI.** INFERENCE — Thông lượng giả định không stall và chưa có margin sản phẩm. Điểm 2/5.

| ID | Severity | Locator | Evidence and assessment (EN) | Bằng chứng và đánh giá (VI) | Verdict and action |
|---|---|---|---|---|---|
| F-008 | Major | §13 PERF-001/002, §15.2 TEST-017, §20 DEC-025/032 | INFERENCE — **Throughput has a no-stall premise and no product margin.** Three 1024-byte transactions in 125 us yield 24.576 MB/s of protocol payload. TEST-017 targets this in a best-case interconnect. Raw PHY capacity of 60 MB/s and raw RAM capacity of 240 MB/s are structural ceilings. Service stalls, arbitration, packet overhead and optional stages need distinct acceptance budgets. | INFERENCE — **Thông lượng giả định không stall và chưa có margin sản phẩm.** Ba giao dịch 1024 byte mỗi 125 µs cho 24,576 MB/s payload. TEST-017 giả định interconnect lý tưởng. 60 MB/s PHY và 240 MB/s RAM chỉ là trần. Stall, arbitration, overhead và pipeline cần budget riêng. | fix · Specify camera bitrate/transport assumptions, worst supported AXI service gap, queue occupancy and lost-microframe limit. Verify the separate 4-cycle UTMI+ 16-bit response bound at worst enabled pipeline combinations. |

#### 13. Software and application ease / Software và ứng dụng

**EN.** INFERENCE — Scatter-gather interrupt estimate exceeds the programmed feature set. Score 2/5.

**VI.** INFERENCE — Ước tính interrupt scatter-gather vượt hợp đồng hiện có. Điểm 2/5.

| ID | Severity | Locator | Evidence and assessment (EN) | Bằng chứng và đánh giá (VI) | Verdict and action |
|---|---|---|---|---|---|
| F-010 | Major | §1.4 FEAT-023, §9, §11.5, §20 DEC-013/039/042 | FACT — **Scatter-gather interrupt estimate exceeds the programmed feature set.** FEAT-023 estimates about 375 interrupts/s using a 64 KB list at 24.576 MB/s. The descriptor preserves last and ioc without interpreting them and endpoint/channel interrupt semantics remain. The list-level rate has no specified mechanism. Generated register comments also retain old window direction according to DEC-039. | FACT — **Ước tính interrupt scatter-gather vượt hợp đồng hiện có.** FEAT-023 dự tính 375 interrupt/s cho list 64 KB. Hardware không xử lý last/ioc. Cơ chế giảm interrupt chưa được quy định. DEC-039 ghi comment CSR đã sinh còn nghĩa direction cũ. | fix · Remove the list-level interrupt claim or implement coalescing/list termination with defined writeback order. Pin the CSR generator including its event sideband, regenerate, and publish a driver sequence for PSTRB, barriers, cache maintenance, re-arm and error recovery. |

#### 14. DFT / Khả năng kiểm thử sản xuất

**EN.** INFERENCE — DFT responsibilities are named without insertion evidence. Score 3/5.

**VI.** INFERENCE — Đã phân trách nhiệm DFT, còn thiếu kết quả insertion. Điểm 3/5.

| ID | Severity | Locator | Evidence and assessment (EN) | Bằng chứng và đánh giá (VI) | Verdict and action |
|---|---|---|---|---|---|
| F-013 | Minor | §16, §17.2, DEP-004 | FACT — **DFT responsibilities are named without insertion evidence.** The HDS assigns scan clocks and RAM memory built-in self-test to the System on Chip team and describes test reset override. The reviewed evidence does not provide a selected macro test interface, scan reset truth table or automatic test pattern generation results. | FACT — **Đã phân trách nhiệm DFT, còn thiếu kết quả insertion.** HDS giao scan clock và memory built-in self-test cho SoC và có reset override. Hồ sơ chưa có interface macro test, bảng reset trong scan hay kết quả ATPG. | fix · Confirm macro and scan test-pin handoff with a mode/reset truth table. Bind the bypass and reset overrides and require ATPG and memory test reports. |

#### 15. Security and RAS / Bảo mật và độ tin cậy

**EN.** INFERENCE — DMA range comparison uses a low-word aperture. Score 2/5.

**VI.** INFERENCE — DMA kiểm tra vùng bằng phần địa chỉ thấp. Điểm 2/5.

| ID | Severity | Locator | Evidence and assessment (EN) | Bằng chứng và đánh giá (VI) | Verdict and action |
|---|---|---|---|---|---|
| F-006 | Major | §3 REQ-IF-014, §8, §18, TEST-035 | FACT — **DMA range comparison uses a low-word aperture.** The 40- and 64-bit Manager configurations assemble addresses using i_dma_hi, while range comparisons use low 32-bit values and lengths. The design can use a bank-local aperture if software locks the bank and the HDS says so. The current generic range wording leaves the high bits outside the stated policy. | FACT — **DMA kiểm tra vùng bằng phần địa chỉ thấp.** Profile 40/64-bit ghép địa chỉ với i_dma_hi nhưng kiểm tra 32 bit thấp và độ dài. Có thể dùng cửa sổ theo bank nếu khóa bank và ghi rõ. Cách viết hiện tại chưa mô tả giới hạn bit cao. | fix · Define a full-width aperture with overflow-safe arithmetic or document and enforce a locked high-address bank. Validate descriptor fetch, writeback and payload ranges including every enabled lane before issuing AXI. |

#### 16. Verification quality / Chất lượng kiểm chứng

**EN.** INFERENCE — Traceability is present but closure is incomplete. Score 2/5.

**VI.** INFERENCE — Có traceability nhưng chưa đạt closure. Điểm 2/5.

| ID | Severity | Locator | Evidence and assessment (EN) | Bằng chứng và đánh giá (VI) | Verdict and action |
|---|---|---|---|---|---|
| F-009 | Major | §15.3–15.4, §19, REQ-VER-003 | FACT — **Traceability is present but closure is incomplete.** All 75 extracted requirements map to tests. The latest retained report gives 184/211 stimulus markers, no measured finite state machine coverage and 14/16 mutants killed. Its directed tests and bounded formal results support selected cases. The only ULPI Subordinate simulation covers Device in three scenarios. | FACT — **Có traceability nhưng chưa đạt closure.** 75 yêu cầu có test liên kết. Báo cáo giữ lại 184/211 stimulus marker, FSM coverage chưa đo và diệt 14/16 mutant. ULPI Subordinate mới có ba kịch bản Device. | fix · Require DUT-observed coverage for critical bins, pin source hashes for each build, reopen uncovered or waived cases explicitly and keep protocol, formal and certification evidence separate. |

#### 17. Documentation and traceability / Tài liệu và truy vết

**EN.** INFERENCE — The release-status language mixes incompatible evidence. Score 3/5.

**VI.** INFERENCE — Trạng thái tài liệu trộn các mức bằng chứng. Điểm 3/5.

| ID | Severity | Locator | Evidence and assessment (EN) | Bằng chứng và đánh giá (VI) | Verdict and action |
|---|---|---|---|---|---|
| F-016 | Major | Front matter, §15, §19, §20 TBD-016 | FACT — **The release-status language mixes incompatible evidence.** The root HDS remains Draft 0.1. TBD-016 says no ASIC library or formal tool was run and says every feature is implemented and simulated. Later mapped logic and bounded formal reports exist, while the verification report shows open closure. An integrator cannot infer a unique qualification baseline from these statements. | FACT — **Trạng thái tài liệu trộn các mức bằng chứng.** HDS vẫn Draft 0.1. TBD-016 nói chưa chạy ASIC library/formal và mọi feature đã mô phỏng. Hồ sơ có logic mapping và bounded formal sau đó, đồng thời còn gap closure. | fix · Create one versioned evidence ledger for accepted requirements, options, RTL hash, methods, results and approval state. Update historical decision notes with links to the superseding evidence. |

#### 18. Integration effort and bring-up / Tích hợp và bring-up

**EN.** INFERENCE — PHY bring-up depends on unresolved vendor timing. Score 2/5.

**VI.** INFERENCE — Bring-up PHY còn phụ thuộc timing của vendor. Điểm 2/5.

| ID | Severity | Locator | Evidence and assessment (EN) | Bằng chứng và đánh giá (VI) | Verdict and action |
|---|---|---|---|---|---|
| F-015 | Major | §6.3 REQ-IF-011, §7.3, §14.4, §20 DEC-025/TBD-007/TBD-015 | FACT — **PHY bring-up depends on unresolved vendor timing.** The host reset OpMode is selectable and defaults to 3. The HDS keeps UTMI+ I/O assumptions and flags converted ULPI timing as uncertain. phyclk_ok reflects reset release according to DEC-012, so it cannot by itself establish ongoing clock activity before a soft reset. | FACT — **Bring-up PHY còn phụ thuộc timing của vendor.** OpMode reset Host có tham số và mặc định 3. HDS dùng giả định timing UTMI+ và ghi bảng ULPI chuyển đổi còn bất định. phyclk_ok phản ánh release reset, chưa xác nhận clock còn chạy. | fix · Freeze PHY model, reset/pin timing and clock restart behavior. Require a live clock indicator or a software sequence that first restarts the PHY and then confirms a fresh acknowledgment. |

#### 19. Market position / So sánh thương mại

**EN.** INFERENCE — Feature breadth is credible, integration effort is higher. Score 3/5.

**VI.** INFERENCE — Tính năng đủ rộng, cần đầu tư thêm cho tích hợp. Điểm 3/5.

| ID | Severity | Locator | Evidence and assessment (EN) | Bằng chứng và đánh giá (VI) | Verdict and action |
|---|---|---|---|---|---|
| F-018 | Observation | §1.3–1.4, §2.1 REF-011/012, §11.5 | INFERENCE — **Feature breadth is credible, integration effort is higher.** The proposed role options, endpoint sizing and integrated DMA have commercial analogues. Synopsys documents buffering and descriptor prefetch, and TI documents a software-supported dual-role USB subsystem. Equivalent software, interoperability and sustained performance evidence are required before claiming parity. | INFERENCE — **Tính năng đủ rộng, cần đầu tư thêm cho tích hợp.** Role option, endpoint sizing và DMA có đối chiếu thương mại. Synopsys có buffering và descriptor prefetch, TI có subsystem dual-role với software. Muốn nói tương đương cần bằng chứng driver, interop và thông lượng. | none · Use public benchmarks as planning references for driver bring-up, prefetch and USB interoperability. |

| Commercial comparison, primary source | Published feature | Review implication |
|---|---|---|
| [Synopsys USB 2.0 HS OTG Controller](https://www.synopsys.com/designware-ip/interface-ip/usb/usb-2-0-hs-otg.html), product page, accessed 2026-11-22 | FACT — Dual role, integrated DMA, selectable buffering, descriptor prefetch and UTMI+ Level 3. | INFERENCE — Similar host/device partition. This project needs performance and interop evidence for its own AXI/ULPI mix. |
| [Texas Instruments AM335x TRM SPRUH73Q](https://www.ti.com/lit/ug/spruh73q/spruh73q.pdf), Rev. Q, December 2019, §§16.2.9, 16.3 | FACT — Host and peripheral modes and CPPI 4.1 DMA. | INFERENCE — Compare DMA ownership and support effort using a reference that ships as a subsystem. |
| [TI AM335x Processor SDK MUSB driver](https://software-dl.ti.com/processor-sdk-linux/esd/docs/latest/linux/Foundational_Components/Kernel/Kernel_Drivers/USB/MUSB.html), accessed 2026-11-22 | FACT — TI documents host and peripheral software support with its DMA platform. | INFERENCE — The VLSIT custom CSR view needs its own controller layer or a compatibility contract. |

**VI.** FACT — Synopsys và TI công bố dual role và DMA. INFERENCE — Dùng các nguồn này để đối chiếu tính năng và chi phí tích hợp software. PPA cần so sánh cùng công nghệ và workload.

#### 20. Actions / Hành động

**EN.** INFERENCE — P0 is the integration entry gate. Start P1 with the narrowed selected product profile and run P2 qualification against its exact revisions.

**VI.** INFERENCE — P0 là điều kiện vào tích hợp. P1 chốt profile sản phẩm. P2 kiểm chứng đúng revision đã chốt.

| Priority | Owner | Completion evidence |
|---|---|---|
| P0 F-001/F-018/F-020 | RTL and verification | Generation, same-edge write, cancellation/reset and Gray credit tests with independent clocks. |
| P0 F-002 | Physical design / SoC | Nonempty constrained endpoint collections, actual pointer delay/skew and active ULPI I/O paths. |
| P0 F-003 | Architecture and interconnect | AXI4 profile and exception behavior pinned against IHI 0022H. Adversarial-in-timing but legal traffic test matrix with complete responses. |
| P1 F-004–F-008/F-010/F-016/F-017/F-019/F-021 | Spec, RTL and software | Single FIFO and DMA/CSR contract, defined LPM/SOF behavior and measured product service budgets. |
| P2 F-009/F-011–F-015 | Verification, board and physical design | Close observed bins, real PHY and OS interoperability, target SRAM, sign-off timing and manufacturing test artifacts. |

#### 21. Evidence appendix / Phụ lục bằng chứng

**EN.** FACT — The extractor found 63 headings, 56 tables, 75 requirement IDs, 37 test IDs, 19 property IDs, 77 numeric claims and 49 assumption/decision/open-item markers. The marker count includes resolved items. All requirements have a test reference. The [inventory](reference/2026-11-22/inventory.json) contains the extracted records.

**VI.** FACT — Có 75 requirement ID và 37 test ID. Tất cả requirement có tham chiếu tới test. 49 marker gồm cả các mục đã xử lý. Truy vết không thay cho bằng chứng chạy.

| Input | Evidence inspected and limit |
|---|---|
| Root HDS | Normative design, decisions and requirement matrix. SHA-256 `1f4ab7e3999c56b9ebea1221673b7fc176b095b28514ac11b50dbf4175ec33a6`. |
| CSR workbook and `csr/` | ASYNC_CSR, CSR and Register_Description sheets, corresponding generator definitions and selected generated metadata/RTL. Workbook SHA-256 `284e1d0297f49486c3965c342750218ded3da5cc472148a269f4a28feb8856f5`. |
| `figures/`, `research/`, `review/`, `rtl_gen/` | Figure and waveform references, research log, historical review and HDS backup inventoried. Figures were assessed through selected linked diagrams and inline HDS timing descriptions. Historical source scripts are supporting artifacts. |
| `rtl/`, `sdc/`, `syn/` | Four profile filelists and selected incident RTL paths were traced. Both SDC files, synthesis summaries and configurations were inspected. Retained reports are historical evidence. |
| `verification/`, `verification/sim/` | Directed benches, plan, test and coverage summaries, selected later reviews and sign-off state. Retained verification report SHA-256 `b82b1788f04765efff427808989cc5aa2150a020142c329e1fc33612a7b4a522`. Current revision simulation, clock/reset structural tool runs, synthesis and sign-off timing remain unverified by this review. |
| Standards | FACT — USB base clauses, LPM, UTMI, ULPI and APB were read from local conversions, with official bundle and AXI4 source checked separately. Conversion fidelity for ULPI Table 5 and the Phase-locked SOF ECN clause remain open. |

FACT — The 2026-11-20 review is preserved. Since that baseline the HDS adds explicit crossing FIFOs, ULPI sleep/wake, a turnaround timing budget, product integration steps and delivered SDC. F-001 and F-002 above supersede the blanket missing-structure and missing-file concerns with specific source mismatches. DEC-036/038/039 and DEC-044–046 record later contract decisions. The current review retains unresolved effects rather than reopening closed issues that have evidence.

INFERENCE — Remaining inputs with direct integration impact are the chosen PHY timing model (TBD-007/TBD-015), the detailed LPM timing baseline (TBD-014), actual SRAM and DFT views (DEP-004), and a synchronized current verification ledger (TBD-016). The setup hold, power, certification and independent verification claims remain open.

FACT — Rule precedence is `rule.md`, then `SKILL.md`, then files under `reference/`.

### A4. Specification review 2026-11-22 - dated report

Source: `review/vlsit_spec_2026-11-22.md`, 339 lines, dated 2026-11-22. Original text kept; headings moved down two levels.

Original title: USB 2.0 Controller specification review / Đánh giá đặc tả USB 2.0 Controller

#### 1. Summary / Tóm tắt

**EN.** FACT — Review of [USB 2.0 Controller HDS Draft 0.1](../spec/VLSIT_USB20_CONTROLLER_HDS.md), workspace baseline over `95a85f5`, dated 2026-11-22. The scorecard gives **2.10/5 (Conditional)**. The integration gate gives **FAIL**. INFERENCE — Continue development and prototype work. Release qualification depends on the three P0 findings and the product-specific evidence listed below.

**VI.** FACT — Bản HDS Draft 0.1 đạt **2,10/5 (Conditional)**. Gate tích hợp **FAIL** do ba Blocker. INFERENCE — Có thể tiếp tục phát triển và làm prototype. Cần sửa ba mục P0 trước khi đủ điều kiện duyệt tích hợp.

| Item | Value |
|---|---:|
| Findings | 21 |
| Critical | 3 |
| High | 15 |
| Medium | 2 |
| Low | 1 |
| Waivable | 0 |
| Fixable | 20 |

FACT — `vlsit_review_gate.py metrics`: `RESULT: FAIL, 21 finding(s)`. Waivers **0/10**. 21 findings traced in 20 root-cause groups. The script's 100% closure field counts assigned fix verdicts among fix/waive dispositions. Fix effectiveness remains open.

[Full bilingual review with 21 chapters](#a3-specification-review-2026-11-22---full-bilingual-review) · [Scorecard](reference/2026-11-22/scorecard.md) · [Inventory](reference/2026-11-22/inventory.json) · [Gate results](reference/2026-11-22/gate.json).

#### 2. Findings / Phát hiện

**EN.** FACT — Severity maps to the shared gate as Blocker → Critical, Major → High, Minor → Medium, Observation → Low. Every proposed change has a follow-up acceptance check.

**VI.** FACT — Cột severity theo thang của gate. Từng mục có bằng chứng, đề xuất xử lý và tiêu chí kiểm tra.

##### F-001 CSR stale update protection missing

- Severity: `Critical` (Blocker)
- Evidence: §7.2 CDC-002, §11.3 REQ-REG-003. `rtl/m_usb2_xreg.sv:164,184-187,418-422, rtl/m_usb2_regs.sv:1407-1424`.
- Assessment: FACT — The HDS requires a per-register generation comparison. The return entry carries a scanner sequence that increments on update pushes. The receive interface discards its tag and the load path decodes enable, kind and slot only. INFERENCE — An earlier hardware update can overwrite a later software value or clear a newly issued command.
- Verdict: `fix`
- Fix: Transport the accepted software generation per slot to the PHY and echo it on returned updates. Compare at conditional load, define simultaneous writes and W1C events separately, and prevent tag reuse until stale entries are impossible.
- Why: An echoed generation ties each return to the exact configuration epoch and prevents stale loads from passing the acceptance check.
- Acceptance check: Run a stalled-PHY re-arm, stale return, same-edge update and tag-wrap regression. Confirm command and status semantics independently.

**VI.** FACT — **Thiếu cơ chế chặn cập nhật CSR cũ.** HDS yêu cầu so sánh generation theo thanh ghi. Entry trả về mang sequence của scanner và đường load chỉ dùng enable, kind, slot. INFERENCE — Update cũ có thể ghi đè giá trị software mới hoặc xóa command vừa phát. Truyền generation theo slot, trả tag với update, kiểm tra trước load và quy định chống quay vòng tag khi entry cũ còn tồn tại. Tách xử lý W1C và write cùng cạnh.


##### F-002 CDC constraints do not identify the actual Gray endpoints

- Severity: `Critical` (Blocker)
- Evidence: §7.2 CDC-001/002/004/007, §17.1.3 EXC-001/002. `sdc/usb2_clocks.sdc:12-32, ../001_AsyncGrayFIFO/rtl/m_vlsit_afifo_rd.sv:80,205-213, rtl/m_usb2_phyif_ulpi.sv:200-203`.
- Assessment: FACT — Pointer selectors use gray_ptr and gray_sync patterns while the reused FIFO uses reg_rgray and u_sync_wr_gray. The clock group cuts both directions and the ULPI input exception needs to remain scoped to its asynchronous receivers. INFERENCE — STA may report clean timing while intended Gray constraints have no effective endpoints.
- Verdict: `fix`
- Fix: Bind actual registered launch Q and first synchronizer D pins, assert nonzero counts and expected bit widths, and use target-tool exception precedence and skew reporting. Keep functional ULPI pin timing active.
- Why: Actual endpoints and verified exception precedence make the implementation enforce the crossing budget that the HDS assumes.
- Acceptance check: Inspect emitted exception and unconstrained-path reports for each wrapper and clock scenario, including both Gray directions.

**VI.** FACT — **SDC chưa trỏ đúng các điểm đầu cuối Gray.** Pattern gray_ptr/gray_sync không khớp tên RTL được truy vết. Clock group cắt hai chiều và ULPI vẫn có đường nhận đồng bộ. INFERENCE — Báo cáo STA có thể sạch trong khi constraint Gray không hữu hiệu. Bind chân Q/D thực tế, kiểm số lượng endpoint, xác minh thứ tự ưu tiên exception và giữ timing cho ULPI active.


##### F-003 AXI3 reference cannot establish the AXI4 subordinate contract

- Severity: `Critical` (Blocker)
- Evidence: §2.1–2.3 REF-010, §6.2–6.3 REQ-IF-006/007. `rtl/m_usb2_top_utmi_axis.sv:170-190, ../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:131-137,166-175,922-955`.
- Assessment: FACT — The HDS calls both interfaces AXI4 while citing AXI3 as its normative text. A Manager can limit what it issues to 16-beat INCR bursts. An interconnect can present valid AXI4 requests outside the FIFO window profile, so the Subordinate boundary needs a supported traffic contract and complete beat/response semantics.
- Verdict: `fix`
- Fix: Pin Arm IHI 0022H AXI4 clauses. Declare the integration profile, excluded attributes, fabric restrictions and defined response/side-effect policy for unsupported legal requests. Add RTL support or integration restrictions where necessary.
- Why: A common request and response contract lets the interconnect and FIFO agree on transfer length and completion under error.
- Acceptance check: Exercise legal unsupported transactions and confirm the declared integration contract with a protocol checker, including burst completion under errors.

**VI.** FACT — **Tham chiếu AXI3 chưa đủ để chốt AXI4 Subordinate.** HDS gọi hai cổng là AXI4 nhưng dùng AXI3 làm chuẩn. Manager có thể giới hạn burst do mình phát. Subordinate cần quy định rõ traffic do fabric đưa tới, cách xử lý số beat và response ngoài profile FIFO. Khóa phiên bản IHI 0022H, giới hạn traffic từ fabric và quy định response, số beat và side effect khi gặp request hợp lệ ngoài profile.


##### F-004 Double buffering has incompatible software contracts

- Severity: `High` (Major)
- Evidence: §3 REQ-FUNC-029, §8, §10.4, §15.2 TEST-023, §20 DEC-040. `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:209,4769-4771,5090,5400`.
- Assessment: FACT — REQ-FUNC-029 and TEST-023 require an enable-controlled two-buffer swap and buf_cur. DEC-040 documents ordinary ring capacity and informational fields with no dedicated swap. A driver following either description can make a different ownership decision.
- Verdict: `fix`
- Fix: Make ring queue overlap the single contract or implement the explicitly controlled feature. For the ring contract, define packet enqueue, dequeue and credits and mark each legacy field reserved or informational in the workbook.
- Why: A single ownership contract lets software use queue state and credits consistently instead of interpreting undocumented buffer toggles.
- Acceptance check: Measure two packets queued, overlap, wrap, partial abort and release. Retire tests that depend on a nonfunctional buf_cur.

**VI.** FACT — **Double buffering có hai hợp đồng software mâu thuẫn.** REQ-FUNC-029 và TEST-023 yêu cầu đổi hai buffer và cập nhật buf_cur. DEC-040 mô tả ring FIFO và các field mang tính thông tin. Driver có thể hiểu sai quyền sở hữu buffer. Chọn ring FIFO làm hợp đồng duy nhất hoặc triển khai cơ chế swap. Nếu dùng ring, đồng bộ workbook, HDS, waveform và test theo packet ownership và credit.


##### F-005 SOF phase cannot be guaranteed when its clock stops

- Severity: `High` (Major)
- Evidence: §3 REQ-FUNC-037, §7.4, §15.2 TEST-034. `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:217,996-998,5101, rtl/m_usb2_host.sv:282,548-577`.
- Assessment: INFERENCE — The HDS requires the Start of Frame (SOF) timebase to continue across host suspend/L1. It also permits PHY clock stop without stating a host exception. The RTL timer uses i_clk_phy. A legal stopped-clock scenario under the written contract cannot advance it.
- Verdict: `fix`
- Fix: Separate the free-running timebase from transmit eligibility. Keep an appropriate Host PHY clock running or move the phase to an always-on timebase with a defined resynchronization tolerance.
- Why: Keeping phase state live preserves its relationship to elapsed time while packet emission is suppressed.
- Acceptance check: Check suspend, L1, clock stop if allowed and first legal SOF after resume at TSCALE=1.

**VI.** INFERENCE — **Không bảo đảm pha SOF khi clock của bộ đếm dừng.** HDS yêu cầu timebase SOF chạy xuyên suspend/L1 của Host và cho phép dừng CLK-PHY mà chưa nêu ngoại lệ Host. RTL đếm theo i_clk_phy, nên không thể tiến khi clock dừng. Tách timebase khỏi điều kiện phát SOF. Giữ clock Host chạy hoặc chuyển pha sang timebase luôn chạy và quy định sai số khi đồng bộ lại.


##### F-006 DMA range comparison uses a low-word aperture

- Severity: `High` (Major)
- Evidence: §3 REQ-IF-014, §8, §18, TEST-035. `rtl/m_usb2_dma.sv:343-344,405-419,441,703, ../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:235,1015`.
- Assessment: FACT — The 40- and 64-bit Manager configurations assemble addresses using i_dma_hi, while range comparisons use low 32-bit values and lengths. The design can use a bank-local aperture if software locks the bank and the HDS says so. The current generic range wording leaves the high bits outside the stated policy.
- Verdict: `fix`
- Fix: Define a full-width aperture with overflow-safe arithmetic or document and enforce a locked high-address bank. Validate descriptor fetch, writeback and payload ranges including every enabled lane before issuing AXI.
- Why: A full-width comparison or locked bank bounds all accepted transactions to the intended physical aperture.
- Acceptance check: Test 32/40/64-bit configurations, high-bank changes while busy, boundary crossings, descriptor and payload rejection and zero AXI side effects.

**VI.** FACT — **DMA kiểm tra vùng bằng phần địa chỉ thấp.** Profile 40/64-bit ghép địa chỉ với i_dma_hi nhưng kiểm tra 32 bit thấp và độ dài. Có thể dùng cửa sổ theo bank nếu khóa bank và ghi rõ. Cách viết hiện tại chưa mô tả giới hạn bit cao. Quy định aperture toàn độ rộng hoặc khóa bank địa chỉ cao. Kiểm tra cả descriptor fetch/writeback và payload bằng số học chống tràn trước khi phát AXI.


##### F-007 RAM organization and legal width combinations conflict

- Severity: `High` (Major)
- Evidence: §8, §10.4–10.5, §17.2, §20 DEC-006/010/041. `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:1004-1030,4757-4781,5206,5366,5370`.
- Assessment: FACT — Sections 10.4, 10.5 and 17.2 require a single-port RAM, while DEC-006 selects 1W1R by default with single port optional. The independent AXI width rows do not expose the UTMI-to-AXI coupling in DEC-010. A separately valid width choice can yield an unsupported configuration.
- Verdict: `fix`
- Fix: Publish one legal matrix including RAM ports, word units, clock, width coupling and profile parameters. Derive guards and memory manifests from that matrix.
- Why: A configuration matrix gives designers and tools one interpretation of memory ports, packing and legal settings.
- Acceptance check: Elaborate each legal tuple and reject independent-width values that violate packing.

**VI.** FACT — **Tổ chức RAM và tổ hợp width hợp lệ chưa đồng nhất.** Mục 10.4, 10.5, 17.2 quy định RAM 1 port, DEC-006 chọn 1W1R mặc định. Bảng AXI width chưa phản ánh quan hệ cố định với UTMI width ở DEC-010. Dùng một ma trận hợp lệ gồm RAM port, đơn vị word, clock và quan hệ width. Sinh checker và manifest từ bảng này.


##### F-008 Throughput has a no-stall premise and no product margin

- Severity: `High` (Major)
- Evidence: §13 PERF-001/002, §15.2 TEST-017, §20 DEC-025/032. `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:4954-4974,5084`.
- Assessment: INFERENCE — Three 1024-byte transactions in 125 us yield 24.576 MB/s of protocol payload. TEST-017 targets this in a best-case interconnect. Raw PHY capacity of 60 MB/s and raw RAM capacity of 240 MB/s are structural ceilings. Service stalls, arbitration, packet overhead and optional stages need distinct acceptance budgets.
- Verdict: `fix`
- Fix: Specify camera bitrate/transport assumptions, worst supported AXI service gap, queue occupancy and lost-microframe limit. Verify the separate 4-cycle UTMI+ 16-bit response bound at worst enabled pipeline combinations.
- Why: A worst-case service budget links packet arrival rates to guaranteed FIFO and bus capacity and identifies the stall margin.
- Acceptance check: Run sustained full-rate data with defined competing traffic and worst accepted stalls at TSCALE=1. Measure gaps and overflow, not just average rate.

**VI.** INFERENCE — **Thông lượng giả định không stall và chưa có margin sản phẩm.** Ba giao dịch 1024 byte mỗi 125 µs cho 24,576 MB/s payload. TEST-017 giả định interconnect lý tưởng. 60 MB/s PHY và 240 MB/s RAM chỉ là trần. Stall, arbitration, overhead và pipeline cần budget riêng. Chốt bitrate, khoảng chờ AXI tối đa, ngưỡng FIFO và số microframe mất. Kiểm tra riêng bound 4 cycle ở UTMI+ 16 bit với tổ hợp pipeline bất lợi.


##### F-009 Traceability is present but closure is incomplete

- Severity: `High` (Major)
- Evidence: §15.3–15.4, §19, REQ-VER-003. `verification/sim/docs/verification_report.md:450-467,515-522,585-614`.
- Assessment: FACT — All 75 extracted requirements map to tests. The latest retained report gives 184/211 stimulus markers, no measured finite state machine coverage and 14/16 mutants killed. Its directed tests and bounded formal results support selected cases. The only ULPI Subordinate simulation covers Device in three scenarios.
- Verdict: `fix`
- Fix: Require DUT-observed coverage for critical bins, pin source hashes for each build, reopen uncovered or waived cases explicitly and keep protocol, formal and certification evidence separate.
- Why: Observed events and hash-pinned builds support closure for the same configuration and sources that will ship.
- Acceptance check: Add host ULPI Subordinate, reset while traffic is outstanding, SOF phase, persistent receive active and independent scoreboards.

**VI.** FACT — **Có traceability nhưng chưa đạt closure.** 75 yêu cầu có test liên kết. Báo cáo giữ lại 184/211 stimulus marker, FSM coverage chưa đo và diệt 14/16 mutant. ULPI Subordinate mới có ba kịch bản Device. Đo bin từ DUT cho luồng quan trọng, ghim hash nguồn từng build và theo dõi bin thiếu. Tách bằng chứng protocol, formal và chứng nhận.


##### F-010 Scatter-gather interrupt estimate exceeds the programmed feature set

- Severity: `High` (Major)
- Evidence: §1.4 FEAT-023, §9, §11.5, §20 DEC-013/039/042. `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:120,1056,4924-4928,5373,5399,5402`.
- Assessment: FACT — FEAT-023 estimates about 375 interrupts/s using a 64 KB list at 24.576 MB/s. The descriptor preserves last and ioc without interpreting them and endpoint/channel interrupt semantics remain. The list-level rate has no specified mechanism. Generated register comments also retain old window direction according to DEC-039.
- Verdict: `fix`
- Fix: Remove the list-level interrupt claim or implement coalescing/list termination with defined writeback order. Pin the CSR generator including its event sideband, regenerate, and publish a driver sequence for PSTRB, barriers, cache maintenance, re-arm and error recovery.
- Why: Matching the driver-visible promise to implemented descriptor behavior makes interrupt rate and software initialization predictable.
- Acceptance check: Publish a reproducible register-generation manifest and test EP0 enumeration plus host/device descriptor flows on a real software stack.

**VI.** FACT — **Ước tính interrupt scatter-gather vượt hợp đồng hiện có.** FEAT-023 dự tính 375 interrupt/s cho list 64 KB. Hardware không xử lý last/ioc. Cơ chế giảm interrupt chưa được quy định. DEC-039 ghi comment CSR đã sinh còn nghĩa direction cũ. Bỏ claim theo list hoặc triển khai coalescing/termination. Ghim generator có sideband, tái sinh CSR và chốt luồng driver gồm barrier, cache, re-arm và lỗi.


##### F-011 FreePDK45 estimate leaves macro and timing implementation open

- Severity: `High` (Major)
- Evidence: §10.5 MEM-001, §14.3, §17.2, §20 DEC-034/035. `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:4772-4781,5032-5043,5202-5213,5394-5395, RTL_REPORT.md:81-105`.
- Assessment: INFERENCE — The existing typical-corner mapping is useful for logic sizing. The report excludes FIFO RAM, interconnect load, clock tree and I/O budgets. It leaves memory latency/collision behavior and product setup/hold feasibility open.
- Verdict: `fix`
- Fix: Qualify the actual SRAM model and macro views for selected widths, ports and collision behavior. Run target multi-corner static timing with I/O, reset recovery/removal and applicable clock modes.
- Why: Physical macro models and analysis views expose setup, hold and SRAM behavior excluded by isolated gate sizing.
- Acceptance check: Deliver macro manifest, synthesis and STA reports with exact options and zero unexplained unconstrained endpoints.

**VI.** INFERENCE — **Ước tính FreePDK45 chưa chốt macro và timing thực tế.** Mapping typical corner dùng để ước tính logic. Báo cáo loại RAM FIFO, tải dây, clock tree và I/O. Cần chốt hành vi macro và setup/hold của sản phẩm. Chọn model và view SRAM theo width/port/collision, chạy STA đa corner với I/O, reset và các mode clock.


##### F-012 Storage and mapped logic are available but product power is open

- Severity: `Medium` (Minor)
- Evidence: §13 area/power, §20 DEC-034. `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:4975-4987, RTL_REPORT.md:81-105`.
- Assessment: FACT — At depth 1024, parity-enabled storage is 33,792 bits at 32-bit rows or 66,560 bits at 64-bit rows, assuming depth counts physical rows per MEM-001. Typical FreePDK45 logic mapping is 119,263 µm² for TOP-MIN-OPT0 and 315,036 µm² for TOP-DUAL-OPT0 excluding FIFO RAM. The HDS gives activity assumptions without a measured power budget.
- Verdict: `fix`
- Fix: State the physical row unit and collect switching activity for sustained video, bulk, idle and suspend and include PHY, SRAM and clock tree in the budget.
- Why: Named workload and technology inputs let power results be reproduced and related to the product duty cycle.
- Acceptance check: Compare power at named voltage, frequency, workload and library corner.

**VI.** FACT — **Có số storage và mapped logic, công suất sản phẩm còn mở.** Ở 1024 row, storage có parity là 33.792 hoặc 66.560 bit, giả sử depth tính theo row vật lý. Mapping typical FreePDK45 cho hai cấu hình là 119.263 và 315.036 µm², chưa tính RAM. HDS còn thiếu power budget đã đo. Chốt đơn vị row và thu switching activity cho video, bulk, idle, suspend cùng PHY, SRAM và clock tree.


##### F-013 DFT responsibilities are named without insertion evidence

- Severity: `Medium` (Minor)
- Evidence: §16, §17.2, DEP-004. `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:5141-5152,5206`.
- Assessment: FACT — The HDS assigns scan clocks and RAM memory built-in self-test to the System on Chip team and describes test reset override. The reviewed evidence does not provide a selected macro test interface, scan reset truth table or automatic test pattern generation results.
- Verdict: `fix`
- Fix: Confirm macro and scan test-pin handoff with a mode/reset truth table. Bind the bypass and reset overrides and require ATPG and memory test reports.
- Why: An explicit test-mode handoff establishes scan reset behavior and keeps the memory test path accessible.
- Acceptance check: Check functional mode, scan shift/capture and memory test entry/exit on the selected SoC configuration.

**VI.** FACT — **Đã phân trách nhiệm DFT, còn thiếu kết quả insertion.** HDS giao scan clock và memory built-in self-test cho SoC và có reset override. Hồ sơ chưa có interface macro test, bảng reset trong scan hay kết quả ATPG. Chốt interface test macro, truth table mode/reset, nối bypass và override, yêu cầu báo cáo ATPG và memory test.


##### F-014 Drone product operating point is still a proposal

- Severity: `High` (Major)
- Evidence: §1.2–1.4 FEAT-012/016/021, §13 PERF-001. `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:56-64,94-120,4962`.
- Assessment: INFERENCE — Host camera and Device companion use cases fit the proposed partition. Camera resolution, format, compression, frame-loss tolerance and AXI service assumptions require a product owner. A power-triggered loss of the camera link also needs defined system impact.
- Verdict: `fix`
- Fix: Select a first release configuration and quantify camera traffic, acceptable dropped frames, CPU servicing load and over-current recovery.
- Why: Quantified product limits make the camera and companion profiles testable against real platform traffic.
- Acceptance check: Run the agreed camera workload at its actual peak payload and saturation margin.

**VI.** INFERENCE — **Operating point của sản phẩm drone còn ở mức đề xuất.** Cấu hình phù hợp hướng camera Host và companion Device. Cần chủ sản phẩm chốt resolution, format, nén, frame loss, điều kiện AXI và tác động khi mất link. Chọn cấu hình phát hành đầu và định lượng traffic, số frame mất chấp nhận được, CPU load và recovery over-current.


##### F-015 PHY bring-up depends on unresolved vendor timing

- Severity: `High` (Major)
- Evidence: §6.3 REQ-IF-011, §7.3, §14.4, §20 DEC-025/TBD-007/TBD-015. `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:922-955,987-998,5044-5057,5343,5385,5407`.
- Assessment: FACT — The host reset OpMode is selectable and defaults to 3. The HDS keeps UTMI+ I/O assumptions and flags converted ULPI timing as uncertain. phyclk_ok reflects reset release according to DEC-012, so it cannot by itself establish ongoing clock activity before a soft reset.
- Verdict: `fix`
- Fix: Freeze PHY model, reset/pin timing and clock restart behavior. Require a live clock indicator or a software sequence that first restarts the PHY and then confirms a fresh acknowledgment.
- Why: A live-clock handshake and chosen PHY timing make the initialization and restart sequence observable.
- Acceptance check: Capture the real PHY startup, chirp, ULPI ownership, suspend/wake and over-current cutoff in board integration tests.

**VI.** FACT — **Bring-up PHY còn phụ thuộc timing của vendor.** OpMode reset Host có tham số và mặc định 3. HDS dùng giả định timing UTMI+ và ghi bảng ULPI chuyển đổi còn bất định. phyclk_ok phản ánh release reset, chưa xác nhận clock còn chạy. Chốt model PHY, timing reset/pin và restart clock. Thêm chỉ thị clock sống hoặc trình tự restart và xác nhận ACK mới.


##### F-016 The release-status language mixes incompatible evidence

- Severity: `High` (Major)
- Evidence: Front matter, §15, §19, §20 TBD-016. `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:1-12,5058-5140,5408, RTL_REPORT.md:81-105, verification/sim/docs/verification_report.md:515-522,609-614`.
- Assessment: FACT — The root HDS remains Draft 0.1. TBD-016 says no ASIC library or formal tool was run and says every feature is implemented and simulated. Later mapped logic and bounded formal reports exist, while the verification report shows open closure. An integrator cannot infer a unique qualification baseline from these statements.
- Verdict: `fix`
- Fix: Create one versioned evidence ledger for accepted requirements, options, RTL hash, methods, results and approval state. Update historical decision notes with links to the superseding evidence.
- Why: A single evidence ledger prevents stale decision text from being read as current release qualification.
- Acceptance check: Audit every capability claim against a specific run, current source hash and approval status.

**VI.** FACT — **Trạng thái tài liệu trộn các mức bằng chứng.** HDS vẫn Draft 0.1. TBD-016 nói chưa chạy ASIC library/formal và mọi feature đã mô phỏng. Hồ sơ có logic mapping và bounded formal sau đó, đồng thời còn gap closure. Lập ledger theo version cho requirement, option, hash RTL, phương pháp, kết quả và duyệt. Gắn link thay thế vào decision cũ.


##### F-017 FIFO capacity alternates between 32-bit words and physical rows

- Severity: `High` (Major)
- Evidence: §8, §9, §10.5. `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:1012-1025,1048-1056,4776`.
- Assessment: FACT — The parameter table says depth in 32-bit words while MEM-001 multiplies the depth by a 32- or 64-bit physical row width. The same numeric depth can mean 4 KiB or 8 KiB at 1024 depending on the interpretation. The workbook and driver need the same unit for region and threshold fields.
- Verdict: `fix`
- Fix: Publish the exact unit of each pointer, length, credit and threshold, and rounding rules for tail bytes and 64-bit packing. Derive legal region ends from physical depth.
- Why: A common address unit makes region limits and tail packing consistent across software and RTL.
- Acceptance check: Check byte counts, padding, region boundaries and thresholds at 32-bit and 64-bit rows.

**VI.** FACT — **Dung lượng FIFO đang dùng lẫn word 32 bit và row vật lý.** Bảng parameter dùng đơn vị word 32 bit, MEM-001 nhân với row 32/64 bit. Depth 1024 có thể được hiểu là 4 KiB hoặc 8 KiB. Workbook và driver cần thống nhất đơn vị. Chốt đơn vị pointer, length, credit, threshold, quy tắc làm tròn tail byte và packing 64 bit. Tính cận vùng từ depth vật lý.


##### F-018 Feature breadth is credible, integration effort is higher

- Severity: `Low` (Observation)
- Evidence: §1.3–1.4, §2.1 REF-011/012, §11.5. `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:66-120,136-139,4916-4928`.
- Assessment: INFERENCE — The proposed role options, endpoint sizing and integrated DMA have commercial analogues. Synopsys documents buffering and descriptor prefetch, and TI documents a software-supported dual-role USB subsystem. Equivalent software, interoperability and sustained performance evidence are required before claiming parity.
- Verdict: `none`

**VI.** INFERENCE — **Tính năng đủ rộng, cần đầu tư thêm cho tích hợp.** Role option, endpoint sizing và DMA có đối chiếu thương mại. Synopsys có buffering và descriptor prefetch, TI có subsystem dual-role với software. Muốn nói tương đương cần bằng chứng driver, interop và thông lượng. Dùng benchmark công khai để lập kế hoạch driver, prefetch và USB interop.


##### F-019 Host data phase has no independent completion watchdog

- Severity: `High` (Major)
- Evidence: §12 ERR-003/005, §20 DEC-043/046. `rtl/m_usb2_host.sv:401,480-492,519-523, verification/sim/docs/verification_report.md:438-440`.
- Assessment: INFERENCE — The response-start timeout is disabled once reception starts. Current next-state branches depend on packet end or a decoded handshake. If a PHY supplies a persistent active indication without a terminator, no bounded return to scheduling is established. This is a recovery issue distinct from the hub end-of-frame rule.
- Verdict: `fix`
- Fix: Add a separate receive-duration watchdog derived from speed, packet size and PHY tolerance. On expiry halt the affected channel, discard uncommitted rows and expose sticky diagnostics.
- Why: An independent receive-duration bound forces recovery even when the response-start timer has already succeeded.
- Acceptance check: Fault-inject a persistent RxActive and prove queues recover without ACK or data commit.

**VI.** INFERENCE — **Host thiếu watchdog độc lập cho data phase.** Timeout chờ bắt đầu phản hồi dừng sau khi nhận dữ liệu. Nếu PHY giữ active mãi thì chưa có đường quay lại scheduler có giới hạn. Đây là vấn đề recovery riêng với yêu cầu hub. Thêm watchdog thời gian nhận theo speed, kích thước và sai số PHY. Khi hết hạn, halt channel, hủy row chưa commit và báo lỗi sticky.


##### F-020 Command credit Gray value crosses from a combinational encoder

- Severity: `High` (Major)
- Evidence: §7.2 CDC-001, §11.3 REQ-REG-002. `rtl/m_usb2_xreg.sv:217-226,243-266`.
- Assessment: FACT — The command credit pop count is registered in CLK-PHY, converted combinationally to Gray and then synchronized. INFERENCE — Skew from simultaneously switching binary bits can glitch the encoded Gray vector. The FIFO full check adds protection against overfill while software-visible credits can still be disturbed.
- Verdict: `fix`
- Fix: Register Gray from the next binary value in CLK-PHY and constrain the registered crossing. Recheck credit behavior across independent clock ratios and soft reset.
- Why: A registered source Gray encoding prevents transient binary encoder outputs from reaching the synchronizer.
- Acceptance check: Verify successive Gray launch values differ by at most one bit and reconcile credit with accepted pushes/pops.

**VI.** FACT — **Gray của bộ đếm credit đi qua encoder tổ hợp.** Pop count được chốt trong CLK-PHY rồi mã hóa Gray tổ hợp trước synchronizer. INFERENCE — Các bit binary đổi cùng cạnh có thể tạo glitch. Cờ full chặn overfill nhưng giá trị credit software vẫn có thể bị nhiễu. Chốt Gray theo next binary ngay trong CLK-PHY rồi constraint điểm crossing. Kiểm tra lại credit khi tỷ lệ clock thay đổi và soft reset.


Illustrative source register. Compute `w_pop_bin_nxt` from the accepted pop and drive the synchronizer from `reg_pop_gray_phy`.

```systemverilog
always_ff @(posedge i_clk_phy, negedge i_rst_n_phy) begin : p_ff_pop_gray
  if (!i_rst_n_phy)
    reg_pop_gray_phy <= '0;
  else
    reg_pop_gray_phy <= w_pop_bin_nxt ^ (w_pop_bin_nxt >> 1);
end
```

##### F-021 The 16-channel AXI window build rejects every request

- Severity: `High` (Major)
- Evidence: §8 PARA_USB2_NUM_DMA_CH, §6.3 REQ-IF-007/009. `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md:1018, rtl/m_usb2_axs.sv:180-181,222-228,306,395`.
- Assessment: FACT — The HDS permits 1 to 16 DMA channels. Both address checks compare a four-bit channel index with PARA_USB2_NUM_DMA_CH[3:0]. At 16 the sliced count becomes zero, so no channel is accepted for AXI reads or writes.
- Verdict: `fix`
- Fix: Compare zero-extended channel indices against the full parameter and guard map indexing using the same bound. Enforce the legal channel range in the configuration check.
- Why: The widened count preserves 16 and allows indices 0 through 15 while continuing to reject addresses outside shorter configurations.
- Acceptance check: Run both Subordinate wrappers at 1, 4, 15 and 16 channels. Check successful accesses to window 15 at 16 and rejection of that same window at 15.

**VI.** FACT — **Cấu hình 16 kênh AXI window từ chối mọi request.** HDS cho phép 1–16 kênh. Hai phép so sánh đọc/ghi cắt số lượng còn 4 bit. Giá trị 16 thành 0 nên mọi channel bị từ chối. Mở rộng index trước khi so với parameter đầy đủ, chỉ đọc bảng map khi index hợp lệ và chặn số kênh ngoài khoảng.

Illustrative bound for the read and write checks. Guard the map lookup with the resulting valid bit.

```systemverilog
assign w_rd_ch_in_range = {28'b0, w_r_ch} < PARA_USB2_NUM_DMA_CH;
assign w_wr_ch_in_range = {28'b0, w_w_ch} < PARA_USB2_NUM_DMA_CH;
```


#### 3. Actions / Hành động

**EN.** INFERENCE — Close F-001, F-002 and F-003 first. In the next RTL pass, correct the DMA channel count and aperture, then close Gray credit launch and host receive recovery. Freeze the product profile, software contract and PHY/memory assumptions before running the end-to-end qualification.

**VI.** INFERENCE — Ưu tiên F-001, F-002, F-003. Trong lượt sửa RTL tiếp theo, xử lý số kênh và aperture DMA, Gray credit và recovery khi Host nhận kéo dài. Chốt profile sản phẩm và điều kiện PHY/RAM trước khi kiểm chứng đầu-cuối.

#### 4. Limits / Giới hạn

**EN.** FACT — The work used source inspection and retained evidence. Fresh simulation, certification, DFT insertion, target library timing, or power measurements are outside the evidence of this run. ULPI timing-table conversion and a clause-level review of the selected Phase-locked SOF ECN remain open. Source hashes and reviewed companions appear in the [evidence appendix](#a3-specification-review-2026-11-22---full-bilingual-review).

**VI.** FACT — Bản review dùng phân tích source và hồ sơ đã lưu. Chưa có kết quả chạy mới về simulation, chứng nhận, DFT insertion, timing target library hoặc công suất. Bảng timing ULPI và bản ECN Phase-locked SOF còn cần đối chiếu.

###### Audit sample / Mẫu kiểm tra

| Sample | Result | Independent evidence within this review |
|---|---|---|
| F-009 | tp | Verification report §§5.0 and 13.2 confirm 184/211 stimulus markers, unmeasured FSM coverage and Device-only ULPI Subordinate scenarios. |
| F-003 | tp | HDS §2.3 uses AXI3 and a 16-beat subset. Arm IHI 0022H §A3.4.1 distinguishes the AXI4 INCR length field and requires complete bursts. |
| F-010 | tp | HDS §1.4 FEAT-023 claims list-level interrupt rates. DEC-013 and §9 explicitly preserve last/ioc without acting on them. |

FACT — Deterministic sample 3/21 (14.3%). A second pass by the same reviewer confirmed 3/3 sampled items. Sample false-positive rate 0/3. The false-negative rate is unmeasured because there is no independently enumerated ground-truth set.

FACT — Rule precedence is `rule.md`, then `SKILL.md`, then files under `reference/`.

## Part B. RTL report (2026-11-21)

### B1. RTL report

Source: `review/RTL_REPORT.md`, 210 lines, dated 2026-11-21. Original text kept; headings moved down two levels.

Original title: USB 2.0 controller RTL report (2026-11-21)

Source of truth: `../spec/../spec/VLSIT_USB20_CONTROLLER_HDS.md` (decisions DEC-001 to DEC-024 and the open items TBD-015, TBD-016 of section 20 record what the RTL does).

#### Files

| Folder / file | Content |
|---|---|
| `rtl/` | 26 hand or generated modules `m_usb2_*.sv`, the generated CSR in `rtl/csr/`, `filelist.f` (last top that was linted) and `filelist_{utmi,ulpi}_{axim,axis}.f`, lint logs, `rtl_check_report.md` |
| `rtl_gen/` | Generators and helpers: `gen_regs.py` (`m_usb2_regs`), `gen_core.py` with `core_body*.py` (`m_usb2_core` and the four wrappers), `fixports.py`, `rewrap.py`, `run_gen.sh`, `run_core.sh`, one-time patch scripts `patch_*.py` that record each edit |
| `verification/` | Scratch simulations (Verilator, `build.sh`, `run_all.sh`, `tb/`): link loop, FIFO, device (UTMI+ 8-bit, 16-bit with AXI 64-bit, ULPI, AXI slave, pipeline options, high-speed chirp, features, high-bandwidth isochronous, scatter-gather), host (UTMI+ 8-bit, 16-bit with AXI 64-bit, ULPI, features, split, isochronous) |
| `syn/` | Yosys (slang front end) scripts and results of the generic-gate synthesis, `cfg.py`, `area.py` |
| `csr/` | Register source `regs_usb2.json`, `gen_csr.py` and the workbook `VLSIT_USB20_CONTROLLER_CSR.xlsx` |

Tops: `m_usb2_top_utmi_axim`, `m_usb2_top_utmi_axis`, `m_usb2_top_ulpi_axim`, `m_usb2_top_ulpi_axis` (all instantiate `m_usb2_core`).

#### Results

| Check | Result |
|---|---|
| Rule check `vlsit_rtl_check.py check rtl/m_usb2_*.sv` | 0 ERROR; warnings CMT-01, HIE-02, NAM-08, PAR-03 (see `rtl/rtl_check_report.md`) |
| Rule check of the generated CSR `rtl/csr/*.sv` | 0 ERROR (the earlier NAM-07 and NAM-TBL findings were removed by renaming fields in the workbook, DEC-021) |
| Verilator lint of the four tops (`vlsit_lint_rtl.py lint filelist_*.f`) | PASS, 0 errors, 263 to 290 warnings (unused bits, empty pins, width truncation of generated indexes, library warnings); extra lint with `PARA_USB2_SG_EN=1` and with 16-bit UTMI+, AXI 64-bit data and 64-bit address: 0 errors |
| Scratch regression `verification/run_all.sh` | 32 runs (26 tests and 6 with all pipeline options on), all 0 errors, log `verification/logs/run_all_final10.log` (final RTL: CSR of generator 3.6, `PARA_USB2_PIPE_AXS`, DEC-033) |
| Turn-around, end of receive to first transmit byte | 8 CLK-PHY without options, 11 with all pipeline options (limit 14) |
| Not run | ASIC STA (the SDC files are untested), synthesis with a technology library, formal, CDC and RDC tools, gate-level or timing simulation, coverage measurement, a UVM or protocol-checker testbench |

##### Scratch simulations (Verilator)

| Test | Covers | Result |
|---|---|---|
| `tb_lnk_loop` 8/16-bit | packet layer loop: tokens, data, CRC5, CRC16, handshakes | 215 checks each, 0 errors |
| `tb_fifo` | FIFO manager, one and two RAM ports, 8/16-bit | 39 checks each, 0 errors |
| `tb_dev_utmi` PIPE 0/1 | device UTMI+ 8-bit, AXI master, SETUP, OUT, IN, NAK, all pipeline options | 185 checks each, 0 errors; turn-around 8 and 11 CLK |
| `tb_dev_utmi16` | device UTMI+ 16-bit, AXI 64-bit | 185 checks, 0 errors |
| `tb_dev_ulpi` | device ULPI | 185 checks, 0 errors |
| `tb_dev_axis` | device with AXI slave windows | 110 checks, 0 errors |
| `tb_dev_chirp` | high-speed chirp handshake | 9 checks, 0 errors |
| `tb_dev_feat` | Test_SE0_NAK, Test_J, Test_Packet, LPM response, suspend, resume, remote wake | 71 checks, 0 errors |
| `tb_dev_hbiso` | high-bandwidth isochronous IN (DATA2, DATA1, DATA0) | 136 checks, 0 errors |
| `tb_dev_sg` | scatter-gather descriptors: two OUT and two IN packets, last and ioc bits kept, overflow, pointer advance, re-arm | 228 checks, 0 errors |
| `tb_host_utmi` | host connect, reset, SOF, OUT, IN | 33 checks, 0 errors |
| `tb_host_feat` | host LPM request, suspend, resume | 43 checks, 0 errors |
| `tb_host_split` | host split transactions: start-split and complete-split of an OUT and an IN, NYET retry | 30 checks, 0 errors |
| `tb_host16` | host UTMI+ 16-bit with AXI 64-bit | 43 checks, 0 errors |
| `tb_host_iso` | host isochronous OUT and IN without handshakes, polling interval | 35 checks, 0 errors |
| `tb_host_ulpi` | host over ULPI: SOF, OUT, IN, PHY register write and read, LPM request, suspend, resume, low-power wake | 51 checks, 0 errors |
| `tb_host_flags` | host `babble` (with channel halt), `iso_inc`, `poll_miss`, `frm_ovr`, over-current filter and power-off (ASM-022) | 13 checks, 0 errors |
| `tb_dev_sg64` | scatter-gather with UTMI+ 16-bit and AXI 64-bit | 228 checks, 0 errors |
| `tb_dev_nyet` | high-speed bulk OUT: NYET with a full FIFO, PING answered NAK then ACK, data after the drain | 141 checks, 0 errors |
| `tb_host_sg` | scatter-gather on host channels (OUT list of two descriptors, IN descriptor with a larger buffer) | 34 checks, 0 errors |
| `tb_dev_ulpi_lp` | device over ULPI: suspend, SuspendM = 0, PHY clock stopped, remote wake request with stp held, wake handshake, `rmt_wake` cleared | 7 checks, 0 errors |

#### Bugs found by the new simulations in this round

| Finding | Where | Decision |
|---|---|---|
| A repeated command (re-arm of an endpoint with `ep_en`) was not seen: the CLK-PHY shadow word kept the consumed command bits | `m_usb2_xreg` | DEC-014 |
| Host could not send the complete-split of an OUT (no queue data), counted the ACK of a start-split IN as an error | `m_usb2_host` | DEC-015 |
| Host LPM request was lost when the handler was busy at the moment the bit rose | `m_usb2_host` | DEC-016 |
| ULPI wake request came from CLK-PHY, which is stopped in low power, and crossed without a synchronizer | `m_usb2_ulpilp`, `m_usb2_core` | DEC-022 |
| PHY register access: `rd_wr` was inverted, so a CSR write ran a read on the ULPI bus | `m_usb2_core` | DEC-023 |
| ULPI register read data was decoded as an RX CMD and changed the line state | `m_usb2_phyif_ulpi` | DEC-024 |
| NYET decision subtracted the packet rows twice (17-bit wrap-around, ACK with a full FIFO) | `m_usb2_dev` | DEC-026 |
| Three old testbenches (`tb_dev_utmi`, `tb_dev_utmi16`, `tb_dev_ulpi`) no longer compiled after a signal rename and had not been rebuilt | testbenches | fixed |

#### Resource estimate (Yosys, generic gates, RAM macro excluded)

Yosys 0.69 with the slang front end, `synth -flatten`, generic gates, the SRAM macro as a black box (`syn/cfg.py`, results in `syn/area_configs.txt`, previous run in `syn/area_configs_prev.txt`). `ltp_len` is the longest topological path in generic gates, not a timing result.

| Configuration | Top | Cells | Flops | ltp_len | Cells before the resource pass |
|---|---|---|---|---|---|
| CFG-MIN (device, 2 endpoints, UTMI+ 8-bit, AXI slave) | `m_usb2_top_utmi_axis` | 30456 | 5602 | 46 | 33123 (-8.1 %) |
| CFG-FC-DEV (device, 6 endpoints, ULPI, AXI slave) | `m_usb2_top_ulpi_axis` | 49066 | 8381 | 52 | 52357 (-6.3 %) |
| CFG-CAM-HOST (host, 8 channels, UTMI+ 16-bit, AXI 64-bit, split) | `m_usb2_top_utmi_axim` | 50482 | 8138 | 60 | 52607 (-4.0 %) |
| CFG-CAM-HOST-SG (same with `PARA_USB2_SG_EN` = 1) | `m_usb2_top_utmi_axim` | 50843 | 8152 | 61 | 52802 (-3.7 %) |
| CFG-DUAL-FULL (dual role, 8 endpoints, 8 channels, LPM, split) | `m_usb2_top_utmi_axim` | 86728 | 13006 | 66 | 91828 (-5.6 %) |

Resource pass (DEC-027): the pointers and row counters of `m_usb2_fifo` and the credit counters of `m_usb2_dma` had the width of the CSR fields (16 and 17 bits) although the RAM needs `clog2(rows)` bits; they now follow the RAM depth. At the default depth `m_usb2_fifo` alone went from 13156 to 10001 cells and from 1307 to 989 flops, and the longest generic path of CFG-MIN from 59 to 46 gates (narrower carry chains). The regression passes unchanged. The comparison column is the run before this pass (`syn/area_configs_r3.txt`). The scatter-gather engine costs 361 cells and 14 flops (0.7 %) in the host configuration. No technology library, no STA and no power estimate exist, so the numbers show relative size only.

#### Standard-cell timing and area (FreePDK45, DEC-034)

`syn/asic_sta.py` maps each design on the OSU FreePDK45 cells (`syn/pdk_freepdk45/gscl45nm.lib`, typical corner, from the PDK archive supplied by the user) and reports the longest combinational delay with the ABC `stime` command after buffering and gate sizing. TOP-MIN is the device-only AXI slave configuration, TOP-HOST the host AXI master configuration, TOP-DUAL the dual-role configuration; PIPE means all pipeline options on.

| Run | Top or module | Period ps | Longest delay ps | Slack ps | Area um2 |
|---|---|---|---|---|---|
| TOP-MIN-OPT0 | `m_usb2_top_utmi_axis` | 6667 | 1560 | 5107 | 119263 |
| TOP-MIN-PIPE | `m_usb2_top_utmi_axis` | 6667 | 1528 | 5139 | 125724 |
| TOP-HOST-OPT0 | `m_usb2_top_utmi_axim` | 6667 | 1513 | 5154 | 186933 |
| TOP-DUAL-OPT0 | `m_usb2_top_utmi_axim` | 6667 | 1490 | 5177 | 315036 |
| TOP-DUAL-PIPE | `m_usb2_top_utmi_axim` | 6667 | 1632 | 5035 | 339760 |
| MOD-dev | `m_usb2_dev` | 8333 | 1010 | 7323 | 27348 |
| MOD-host | `m_usb2_host` | 8333 | 1549 | 6784 | 25614 |
| MOD-fifo | `m_usb2_fifo` | 8333 | 1328 | 7005 | 35158 |
| MOD-lnk | `m_usb2_lnk` | 8333 | 1146 | 7187 | 5848 |
| MOD-spd | `m_usb2_spd` | 8333 | 1518 | 6815 | 4608 |
| MOD-axs | `m_usb2_axs` | 6667 | 999 | 5668 | 10369 |
| MOD-dma | `m_usb2_dma` | 6667 | 1287 | 5380 | 28740 |
| MOD-csr | `m_vlsit_csr_usb2` | 6667 | 815 | 5852 | 83098 |

Reading: the longest combinational delay is 1.49 to 1.63 ns for every top. Adding the flip-flop clock-to-output delay (0.4 to 1.7 ns in this library, depending on load) and setup time (up to 0.6 ns) gives less than 4 ns, below the 6.67 ns period of CLK-BUS at 150 MHz and the 8.33 ns period of CLK-PHY at 120 MHz, with the pipeline options off. The pipeline options do not shorten the longest path of the whole chip in this library (1.56 to 1.53 ns for TOP-MIN, 1.49 to 1.63 ns for TOP-DUAL, within mapping noise); they cost 5 to 8 percent area and stay available for wire-dominated or FPGA targets.

Limits of this measurement: no wire load, no clock tree, typical corner only, FIFO RAM macro excluded, IO budgets of `sdc/usb2_io.sdc` not applied, a 31-cell library with one resettable flip-flop. It is a pre-layout estimate, not a sign-off STA.

Status (DEC-035, accepted by the user on 2026-11-21): the 120 MHz CLK-PHY and 150 MHz CLK-BUS targets are met in this pre-layout estimate and are not signed off; the timing optimization round is closed.

#### FPGA place-and-route timing (nextpnr-ecp5)

Yosys `synth_ecp5` and nextpnr-ecp5 (LFE5UM5G-85F, speed grade 8, seed 1, target 60 MHz on both clocks, `syn/fpga.py`, results in `syn/fpga_results.txt` and the `fpga_*_pnr.log` files). This is a placed-and-routed result on one real FPGA family: it is not an ASIC number, but it shows which clock limits the design and what the timing options do. Configuration of all three rows: device, 2 endpoints, UTMI+ 8-bit, AXI slave, FIFO depth 256.

| Configuration | LUT4 | FF | Fmax CLK-PHY (target 60 MHz) | Fmax CLK-BUS |
|---|---|---|---|---|
| first measurement, all options 0 | 11623 | 4863 | 95.5 MHz | 99.7 MHz |
| first measurement, `PIPE_PHY_IN`, `PIPE_RX`, `PIPE_CRC`, `PIPE_XREG` = 1 | 11693 | 5421 | 98.3 MHz | 122.2 MHz |
| first measurement, the four options and `RAM_1P` = 1 | 11631 | 5345 | 93.4 MHz | 111.2 MHz |
| **after the optimization of `m_usb2_xreg` (DEC-025), all options 0** | **11590** | **4863** | **99.6 MHz** | **118.4 MHz** |
| after DEC-025, the four options and `PIPE_MODE` = 1 | 11607 | 5428 | 94.2 MHz | 109.1 MHz |

Optimization iteration: the report of the first measurement showed that the critical path of CLK-PHY ended in the update FIFO of `m_usb2_xreg` and passed through the push decision, which depended on the 32-bit comparison of a published word with the pushed one. The scanner now decides from the registered dirty flag that was already there (DEC-025). With all options off this gave 33 fewer LUT4 and no extra flop, CLK-BUS from 99.7 to 118.4 MHz (+19 %) and CLK-PHY from 95.5 to 99.6 MHz (+4 %). The new critical path of CLK-PHY (about 100 MHz) starts at the receive-valid flop and runs through a carry chain; the synthesized names do not say which counter it is, so it was not attributed. The option `PARA_USB2_PIPE_MODE` was added for the mode outputs of the speed engine, which appeared in the names of the first critical path; its measured effect is inside the placer spread.

Target-driven runs (DEC-029, `syn/fpga_target.py`, LPF targets CLK-PHY 120 MHz and CLK-BUS 150 MHz, same device, three seeds per row, results in `syn/fpga_target_results.txt` and `fpgat_*.log`). Fmax in MHz as reported after routing:

| Configuration (UTMI+ 8-bit device) | LUT4 / FF | CLK-PHY seeds 1, 2, 3 (mean) | CLK-BUS seeds 1, 2, 3 (mean) |
|---|---|---|---|
| all options 0, before `PIPE_XREG` stages the update FIFO | 10766 / 4623 | 100.7, 104.8, 100.8 (102.1) | 106.6, 111.0, 97.6 (105.1) |
| the four options and `PIPE_MODE` = 1, before that change | 10848 / 5188 | 99.4, 99.5, 100.5 (99.8) | 112.3, 112.2, 118.5 (114.3) |
| all options 0, after | 10828 / 4623 | 104.1, 103.6, 100.4 (102.7) | 102.7, 122.3, 95.2 (106.7) |
| the four options and `PIPE_MODE` = 1, after | 10808 / 5228 | 108.7, 103.6, 104.4 (105.6) | 97.8, 109.1, 92.8 (99.9) |

Result: no configuration reaches 120 MHz / 150 MHz; all close at about 100 MHz on both clocks, 1.7 times the 60 MHz of the PHY. The means of the rows differ by less than the spread between seeds of one row (up to 27 MHz on CLK-BUS), so no option set is shown to be better; the critical paths of the last runs are routing-dominated (about 78 % of the path on CLK-PHY and over 90 % on CLK-BUS is routing, 2.0 ns logic against 7.2 ns routing on CLK-PHY), which points to placement and reset fanout on this FPGA more than to logic depth. The options are therefore kept as a way to trade flops for logic depth where a technology needs it, not as a measured gain on this FPGA. Finding while testing them: the pipeline options must not change function, so the device tests that have a `PIPE` parameter (`tb_dev_utmi`, `tb_dev_feat`, `tb_dev_hbiso`, `tb_dev_chirp`, `tb_dev_sg`, `tb_dev_nyet`) now run with `PIPE` = 0 and 1; running the high-bandwidth test with the options exposed a bug of the testbench AXI read model (it dropped the last beat when `rready` was low), fixed in all 18 testbenches that use it.

Reading: both clocks meet the 60 MHz of a UTMI+ 8-bit PHY with about 65 % margin without any option (a 16-bit PHY needs only 30 MHz). The pipeline options cost 70 LUT4 and 540 to 560 flops and the placer results with them (93 to 98 MHz on CLK-PHY, 109 to 122 MHz on CLK-BUS) are not better than the optimized baseline beyond the run-to-run spread, which was not measured (one seed per row, the rows differ by up to 5 % without any change of the clock path), so on this FPGA at 60 MHz no option is needed; they stay in the design for the cases where a technology is slower. Latency is measured in simulation, not here (DEC-028): the first transmitted byte follows the fall of `rxactive` after 4 CLK-PHY cycles (one to the end-of-packet event, one to the transmit request, two to `txvalid`), i.e. 32 high-speed bit times against the REF-001 window of 8 to 192; the testbench figure of 8 cycles (11 with all pipeline options, limit 14) includes its own receive-end delay. No cycle was removed because the margin to the minimum is what keeps the answer legal.

##### Round 2: logic depth reduction (DEC-031) and CSR of generator 3.6 (DEC-030)

Longest topological path per module (generic gates): device 58 to 48, host 65 to 49, FIFO manager 52 to 39.

| Configuration | Cells before | Cells after | Flops after | Longest path before | after |
|---|---|---|---|---|---|
| CFG-MIN | 30456 | 30514 | 5587 | 46 | 45 |
| CFG-FC-DEV | 49066 | 49926 | 8366 | 52 | 45 |
| CFG-CAM-HOST | 50482 | 50473 | 8156 | 60 | 46 |
| CFG-CAM-HOST-SG | 50843 | 50771 | 8170 | 61 | 46 |
| CFG-DUAL-FULL | 86728 | 87651 | 13010 | 66 | 50 |

Target-driven FPGA runs after the change (`syn/fpga_target.py`, device-only configuration, LFE5UM5G-85F speed 8, targets CLK-PHY 120 MHz and CLK-BUS 150 MHz):

| Configuration | Seed | LUT4 | FF | CLK-PHY MHz | CLK-BUS MHz |
|---|---|---|---|---|---|
| OPT0 | 1 | 10909 | 4608 | 103.3 | 97.9 |
| OPT0 | 2 | 10909 | 4608 | 120.4 | 94.9 |
| OPT0 | 3 | 10909 | 4608 | 113.0 | 120.1 |
| PIPE-ALL | 1 | 11220 | 5213 | 124.0 | 117.4 |
| PIPE-ALL | 2 | 11220 | 5213 | 120.6 | 125.0 |
| PIPE-ALL | 3 | 11220 | 5213 | 127.5 | 128.4 |

Reading: with all pipeline options on, CLK-PHY meets the 120 MHz target on all three seeds (before: 103.6 to 108.7 MHz) and CLK-BUS reaches 117 to 128 MHz (before: 93 to 109 MHz); the 150 MHz CLK-BUS target is not reached. With the options off the result still depends on the seed (CLK-PHY 103 to 120 MHz). The pipeline options now show a measured benefit on both clocks. These are FPGA numbers; no ASIC STA was run because no technology library or STA tool is available.

##### Round 3: `PARA_USB2_PIPE_AXS` (DEC-032) and timing-weighted placement

`PIPE-ALL` now includes `PARA_USB2_PIPE_AXS`; `syn/fpga_target.py` runs the placer with `--placer-heap-critexp 4 --placer-heap-timingweight 20` (best of eight placer settings tried on seed 1).

| Configuration | Seed | LUT4 | FF | CLK-PHY MHz | CLK-BUS MHz |
|---|---|---|---|---|---|
| OPT0 | 1 | 10963 | 4608 | 114.6 | 129.6 |
| OPT0 | 2 | 10963 | 4608 | 110.1 | 105.7 |
| OPT0 | 3 | 10963 | 4608 | 111.5 | 120.0 |
| PIPE-ALL | 1 | 11365 | 5252 | 124.5 | 136.4 |
| PIPE-ALL | 2 | 11365 | 5252 | 120.7 | 128.5 |
| PIPE-ALL | 3 | 11365 | 5252 | 128.5 | 128.3 |

Reading: CLK-PHY meets 120 MHz on all seeds with the options on (twice the 60 MHz the PHY needs). CLK-BUS reaches 128 to 136 MHz and does not meet the 150 MHz target. The CLK-BUS critical path has 7 to 8 LUT levels (1.3 to 2.0 ns of logic) and 6.4 to 7.9 ns of routing between cells placed far apart, also in a run without IO pads (`--out-of-context`, 109 MHz with the default placer); the limit is placement and routing of this FPGA flow, not logic depth. `PARA_USB2_PIPE_AXS` alone gave no measurable CLK-BUS gain. No ASIC STA was run (no technology library, no STA tool).

##### Round 4: narrower counters in `m_usb2_axs` (DEC-033)

Device-only FPGA configuration: LUT4 10963 to 10809 and FF 4608 to 4535 with the options off; LUT4 11365 to 10680 and FF 5252 to 5179 with all pipeline options on. Fmax after the change, same placer settings:

| Configuration | Seed | CLK-PHY MHz | CLK-BUS MHz |
|---|---|---|---|
| OPT0 | 1 | 114.7 | 128.5 |
| OPT0 | 2 | 112.5 | 118.2 |
| OPT0 | 3 | 119.4 | 102.3 |
| PIPE-ALL | 1 | 120.3 | 125.2 |
| PIPE-ALL | 2 | 112.7 | 105.1 |
| PIPE-ALL | 3 | 112.4 | 129.8 |

Reading: the seed-to-seed spread (about 25 MHz on CLK-BUS, also seen in an eleven-seed sweep of the previous netlist: CLK-PHY 104 to 129 MHz, CLK-BUS 109 to 136 MHz) is larger than the effect of any RTL change of rounds 3 and 4. With this flow the Fmax of this design is limited by placement and routing (critical paths of 7 to 8 LUT levels with 75 to 85 percent routing delay); it cannot show whether the 150 MHz CLK-BUS target is reachable. That needs a technology library and an STA tool, or a vendor FPGA flow.

#### Pipeline and resource options (all default 0)

`PARA_USB2_PIPE_PHY_IN` (UTMI+ receive pins), `PARA_USB2_PIPE_RX` (link input), `PARA_USB2_PIPE_CRC` (before CRC16 and field processing), `PARA_USB2_PIPE_XREG` (shadow words), `PARA_USB2_RAM_1P` (single-port serialization of the RAM accesses), `PARA_USB2_RAM_PAR_EN` (parity), and build options that remove logic: `PARA_USB2_ROLE`, `PARA_USB2_NUM_EP`, `PARA_USB2_NUM_HC`, `PARA_USB2_FIFO_DEPTH`, `PARA_USB2_LPM_EN`, `PARA_USB2_SPLIT_EN`, `PARA_USB2_DBUF_EN`, `PARA_USB2_SG_EN`.

#### Implemented, simplified, not implemented

Implemented and simulated: packet layer for 8-bit and 16-bit UTMI+ and ULPI (CRC5, CRC16, PID check, EXT/LPM extended token decode), device engine (SETUP, OUT, IN, PING, NAK, NYET, STALL, toggle, high-bandwidth isochronous IN, LPM response, Test_SE0_NAK), host engine (SOF, scheduler, OUT, IN, split transactions, isochronous, LPM request, suspend, resume), speed engine (device and host chirp, suspend, resume, remote wake, test modes), FIFO manager with credit-based bus port, AXI master DMA (INCR bursts, 4 KB rule, scatter-gather descriptors), AXI slave windows, ULPI adapter (TX CMD, RX CMD, register access, low-power wake), CSR integration with the shadow-word crossing.

Every feature of the specification is implemented and has a directed simulation; the limits that remain are recorded in TBD-016 (fixed AXI width, `last` and `ioc` not interpreted, no ASIC library, ASIC STA, CDC or formal tool).

Simplified (DEC-007 to DEC-013): double buffering is the ring only; one AXI beat is one RAM row so `AXI_DATA_W` = 4 x UTMI+ width; DMA buffer addresses must be row aligned; scatter-gather uses one descriptor per packet and does not interpret `last` and `ioc`.

Assumptions to confirm: host reset SE0 drive with OpMode 3 (TBD-015), ULPI behavior against a real PHY (the PHY model of the scratch tests was written from the REF-007 text), UTMI+ and ULPI texts of the converted standards are unofficial copies.

#### Commands

```sh
sh rtl_gen/run_gen.sh          # regenerate m_usb2_regs from csr/regs_usb2.json and rtl/csr
sh rtl_gen/run_core.sh         # regenerate m_usb2_core and the four wrappers
sh verification/run_all.sh     # scratch regression (needs the Verilator recipe of the OSS CAD Suite note)
python syn/cfg.py            # generic-gate synthesis of five configurations (run in rtl/, PATH with yosys)
```

## Part C. Change plans and reproduction (2026-11-25 to 2026-12-09)

### C1. Change plan: compatibility with commercial UTMI+/ULPI PHYs

Source: `review/2026-11-25_phy_compat_change_plan.md`, 87 lines, dated 2026-11-25. Original text kept; headings moved down two levels.

Original title: Change plan: compatibility with commercial UTMI+/ULPI PHYs (TBD-017 and related)

Date: 2026-11-25. Status: PROPOSED, waiting for the designer's approval (no RTL changed yet).

#### 1. Reference used

ULPI 1.1 Table 40 "DP/DM termination vs. signaling mode", as reproduced in the Microchip USB3320 data sheet DS00001792E
Table 5-1 (its Note 1: "This is the same as Table 40, Section 4.4 of the ULPI 1.1 specification"; Note 5-1: operation is not
ensured in a combination that is not defined). The Microchip USB3500 UTMI+ PHY data sheet DS00002103A Table 5-1 gives the same
rows for UTMI+. Both mark OpMode 11b as reserved / optional and not implemented (USB3320 section 6.2.4.5); so do the TI TUSB1210
(SLLSE09J 7.5.5) and the Intel UTMI 1.05 specification (OpMode 3 reserved).

Defined rows (XcvrSelect / TermSelect / OpMode / DpPulldown, DmPulldown):

| Mode | Row | Mode | Row |
|---|---|---|---|
| Host chirp | 00 / 0 / 10 / 1,1 (HS terminations on) | Peripheral chirp | 00 / 1 / 10 / 0,0 |
| Host high-speed | 00 / 0 / 00 / 1,1 (HS terminations on) | Peripheral high-speed | 00 / 0 / 00 / 0,0 |
| Host full-speed | X1 / 1 / 00 / 1,1 | Peripheral full-speed | 01 / 1 / 00 / 0,0 |
| Host HS/FS suspend | 01 / 1 / 00 / 1,1 | Peripheral HS/FS suspend | 01 / 1 / 00 / 0,0 |
| Host HS/FS resume | 01 / 1 / 10 / 1,1 | Peripheral HS/FS resume | 01 / 1 / 10 / 0,0 |
| Host low-speed, LS suspend | 10 / 1 / 00 / 1,1 | Peripheral LS (not used by the IP) | 10 / 1 / 00 / 0,0 |
| Host LS resume | 10 / 1 / 10 / 1,1 | Tri-state drivers | XX / X / 01 / X |
| Host Test_J/Test_K | 00 / 0 / 10 / 1,1 | Power-up or VBUS < VSessEnd | 01 / 0 / 00 / 1,1 |

#### 2. Findings (RTL `m_usb2_spd.sv`, process `p_com_mode`, against the table)

| ID | State of the IP | Row driven now | Defined row | Effect on a real bus | Spec 6.3 |
|---|---|---|---|---|---|
| PHY-01 (TBD-017) | Host port reset SE0 (`HP_SE0`) and the rest of the reset of a full- or low-speed port (`HP_RSTW`) | 01 / 1 / 11 | none; SE0 is obtained with the HS terminations: 00 / 0 / 00 (host high-speed row, no transmit) | OpMode 11b is not implemented by common PHYs; with OpMode 11b and no transmit the line stays J (device pull-up), so no reset: no device can be enumerated | row "Host reset (SE0) and chirp" is ambiguous |
| PHY-02 | Host port suspended at high speed (`HP_SUSP`, speed HS) | 00 / 0 / 00, SuspendM 0 | 01 / 1 / 00 | the 45 ohm terminations keep the line at SE0 while the device expects J; a suspended HS device sees SE0 for more than 3 ms and resets (USB 2.0 7.1.7.6) | no host suspend row |
| PHY-03 | Host resume of a high-speed port (`HP_RESM`, speed HS) | 00 / 0 / 10 | 01 / 1 / 10 | resume K is full-speed signaling (USB 2.0 7.1.7.7); K driven by the HS transmitter into HS terminations is not the specified signal | no host resume row |
| PHY-04 | Device suspended after high-speed operation (`DV_SUSP` with reg_hs = 1, also L1) | 00 / 0 / 00, SuspendM 0 | 01 / 1 / 00 | the D+ pull-up is removed in suspend: the hub sees a disconnect (USB 2.0 7.1.7.6 requires the device to revert to full-speed terminations) | violates the spec row "Device suspend 01b / 1 / 00b, TermSelect stays FS" |
| PHY-05 | Device not connected (`DV_OFF`, soft_conn = 0) | 01 / 0 / 00 / 0,0 | tri-state 01 / 0 / 01 (non-driving, UTMI 1.05 mode 1 "soft disconnect") | combination not defined: operation not ensured | no row |
| PHY-06 | ULPI OTG Control written by the IP | DrvVbusExternal = 0 always | PHYs that switch VBUS through their CPEN pin need DrvVbusExternal = 1 with DrvVbus (TUSB1210 7.5.11) | CPEN never drives; `o_vbus_pwr_en` must be used instead | section 14.5.6 |
| PHY-07 (TBD-018) | ULPI Interface Control AutoResume | never written (PHY default) | TUSB1210 default 1; USB3320 default 0, "should be enabled for Host applications" | host resume behavior differs between PHYs; not verified | section 14.5.6 |

Why the regression did not see PHY-01 to PHY-05: the PHY models of the testbench do not derive the line state from the
termination rows, and the checks mask the mode pins in these states (device suspend: `WP` mask = SuspendM only; host suspend
and resume: no mode-pin check; host reset: the scenario itself drives SE0 after checking OpMode 11b). This is the same class
of weak oracle as INTEGRITY_HOLD and is reported in verification/docs/bugs.md when the plan is executed.

#### 3. Proposed changes

RTL (`rtl/m_usb2_spd.sv`, plus parameter plumbing in `m_usb2_core.sv`, the four wrappers and `m_usb2_cfgchk.sv`):

1. PHY-01: `HP_SE0` and `HP_RSTW` (all speeds) drive 00 / 0 / 00 (host high-speed row). Remove `PARA_USB2_RST_OPMODE`
   (decision D1 below).
2. PHY-02: `HP_SUSP` drives 01 / 1 / 00 for a high- or full-speed port, 10 / 1 / 00 for a low-speed port.
3. PHY-03: `HP_RESM` drives 01 / 1 / 10 for a high- or full-speed port, 10 / 1 / 10 for a low-speed port; after the resume a
   high-speed port returns to 00 / 0 / 00 (existing `HP_EN` row).
4. PHY-04: `DV_SUSP` drives 01 / 1 / 00 for every speed; `reg_hs` stays to return to high speed after the resume.
5. PHY-05: `DV_OFF` drives the tri-state row 01 / 0 / 01 (decision D3).
6. PHY-06: decision D2.
7. PHY-07: no RTL change; verification item (TBD-018).

Verification:

1. PHY models (`tb_usb2_utmi_axim.sv` checker and `ulpi_phy_bfm.sv`): assertion `a_phy_row` that every mode combination
   on the pins (UTMI+) or written to Function Control and OTG Control (ULPI) is a defined row of Table 40 for the role;
   ULPI BFM option to reject OpMode 11b writes.
2. Line-state model: in host reset the model drives SE0 only when the HS terminations are on (00 / 0 / x) instead of the
   scenario forcing SE0; same for device suspend (J only with TermSelect 1).
3. Scenario checks with full masks: host reset row 00 / 0 / 00, host suspend 01 / 1 / 00 and resume 01 / 1 / 10, device
   suspend 01 / 1 / 00, device soft-disconnect tri-state row; new checkpoint IDs in the headers.
4. Mutants M28 to M32 re-inserting each old row; each must be killed.
5. Rebuild, full regression, run_builds, oracle audit of the changed generators, testcase review, priority waveforms.

Specification:

1. Section 6.3 table replaced by the full Table 40 row set with the IP state of each row; REQ-IF-012 cites ULPI 1.1 Table 40.
2. DEC-048 (new) records PHY-01 to PHY-05; TBD-015 superseded, TBD-017 closed; DEC-009 text corrected (host reset SE0).
3. Section 14.5 updated (host role no longer blocked; PHY-06 and PHY-07 guidance); section 14.4 and parameter table 8.
4. REF-014 (USB3320 DS00001792E), REF-015 (USB3500 DS00002103A), REF-016 (Intel UTMI 1.05) added.

Research notes for the release (`research/`): one Markdown note per document with the facts used (tables of values, section
numbers, short quotations) and the source link. The vendor data sheets themselves are copyrighted and are not copied into the
repository; the PDFs stay in `C:\HQuan\007_Document\USB\utmi_ulpi` (local).

#### 4. Decisions for the designer

- D1, `PARA_USB2_RST_OPMODE`: (A, recommended) remove it, the reset row becomes fixed; (B) keep it as a legacy option that
  selects the old row for a PHY that implements OpMode 11b.
- D2, DrvVbusExternal: (A, recommended) build parameter `PARA_USB2_ULPI_EXT_VBUS` (default 0) that writes DrvVbusExternal =
  DrvVbus, so a PHY can drive its CPEN pin; (B) a new CSR bit (needs the CSR workbook and the generator); (C) no change,
  document `o_vbus_pwr_en` only.
- D3, device soft-disconnect row: (A, recommended) tri-state row (OpMode 01); (B) keep the current row.

### C2. Change plan: UTMI+ wake from suspend with CLK-PHY stopped

Source: `review/2026-11-26_utmi_clkstop_wake_change_plan.md`, 130 lines, dated 2026-11-26. Original text kept; headings moved down two levels.

Original title: Change plan: UTMI+ wake from suspend with CLK-PHY stopped (FND-015, option B)

Date: 2026-11-26. Status: **PLAN, waiting for approval. No RTL or specification change has been made.**
Selected by the user on 2026-11-26: option B (always-on wake detector in CLK-BUS), among A (integration rule only),
B and C (fully asynchronous wake).

#### 1. Problem

| Item | Evidence |
|---|---|
| A UTMI+ PHY may stop CLK while SuspendM is low and restarts it only after SuspendM is negated: first CLK transition no later than 5.6 ms after SuspendM negation | UTMI 1.05 p. 21 and p. 48 ("internal oscillator and clocks of the transceiver are assumed to be powered down"); USB3500 DS00002103A Table 4-2 TSTART 2.25 to 3.5 ms, p. 29 |
| The link must negate SuspendM without the PHY clock: "SuspendM is combinatorially negated at time T0 by the SIE" when reset arrives during suspend | UTMI 1.05 p. 48 (also USB3500 p. 32 to 33) |
| In this IP every wake decision of a UTMI+ build is made by `m_usb2_spd` in CLK-PHY (`p_ff_fsm_dv`, `p_ff_fsm_hp`, `reg_suspend_n`); `m_usb2_phyif_utmi` passes `o_utmi_suspend_n = i_suspend_n` | `rtl/m_usb2_spd.sv` lines 332 to 339 and 905 to 913; `rtl/m_usb2_phyif_utmi.sv` line 153 |
| Result: a suspended device never sees the host resume K or a reset SE0; a suspended host never acts on `u2_hport.port_res` (the register command waits in the CLK-BUS to CLK-PHY FIFO) | `t_dir_clkstop` FAIL r2108 (device) and r2109 (host), harness clock-stop model `PCLKA` |
| The ULPI builds already solve the same problem with `m_usb2_ulpilp` in CLK-BUS (DEC-022, CDC-007, SVA-014) | `rtl/m_usb2_ulpilp.sv` |

#### 2. Proposed design (option B)

##### 2.1 New module `m_usb2_utmilp` (CLK-BUS, always on, reset `i_rst_n_bus`)

The UTMI+ twin of `m_usb2_ulpilp`, instantiated only in the UTMI+ branch of `m_usb2_core`.

| Port | Dir | Width | Domain | Meaning |
|---|---|---|---|---|
| `i_clk_bus`, `i_rst_n_bus` | in | 1 | CLK-BUS | clock and reset of the always-on logic |
| `i_utmi_linestate` | in | 2 | asynchronous | raw LineState pins (not the PIPE-registered copy, which stops with CLK-PHY) |
| `i_suspend_n_phy` | in | 1 | CLK-PHY flop | `reg_suspend_n` of `m_usb2_spd` (registered SuspendM request of the speed engine) |
| `i_wake_req` | in | 1 | CLK-BUS | existing `w_wake_csr`: device remote wake (`rmt_wake` and `rmt_wake_en`) or host `port_res` |
| `o_wake` | out | 1 | CLK-BUS flop | SuspendM release request, ORed into `o_utmi_suspend_n` |

Behaviour:

| Step | Condition (all signals in CLK-BUS after the library synchronizers) | Action |
|---|---|---|
| Arm | synchronized `i_suspend_n_phy` falls (the engine entered suspend or L1) | wait `LPARA_UTMILP_SETTLE` cycles, then store the synchronized LineState as the idle value (J of the port speed: 01b for full or high speed, 10b for low speed, so no speed information is needed) |
| Line wake | armed, and the synchronized LineState differs from the stored idle value for `LPARA_UTMILP_FLT` consecutive cycles (K = resume or remote wake, SE0 = reset or disconnect) | set `o_wake` |
| Software wake | armed, `i_wake_req` = 1, no software wake yet in this suspend period (`reg_woke`, as in `m_usb2_ulpilp`) | set `o_wake` |
| Hand-off | `o_wake` = 1 and the synchronized `i_suspend_n_phy` = 1 (CLK-PHY runs and the engine has left suspend) | clear `o_wake`; the engine now drives SuspendM alone |
| Spurious wake | `o_wake` = 1 from a line wake, the engine is still suspended and the line is back at the idle value for `LPARA_UTMILP_FLT` cycles | clear `o_wake` and re-arm: SuspendM falls again and the PHY may stop its clock |
| Not suspended | synchronized `i_suspend_n_phy` = 1 | disarmed, `o_wake` = 0 |

Pin: `o_utmi_suspend_n = i_suspend_n | i_wake_aon` in `m_usb2_phyif_utmi` (new input `i_wake_aon`), as `o_ulpi_stp = reg_stp | i_stp_lp` in the ULPI adapter.
The OR of two flops cannot glitch, because `o_wake` falls only while the CLK-PHY flop is already 1 (hand-off) or while both requests are meant to be low (spurious wake). This is checked by the new assertion SVA-017.

Proposed constants (Q4): `LPARA_UTMILP_FLT = 4` and `LPARA_UTMILP_SETTLE = 4` CLK-BUS cycles. Worst-case added delay at the slowest CLK-BUS (30 MHz, section 7.1): 2 synchronizer + 4 filter + 1 output cycles = about 0.23 us. That is small next to the 5.6 ms PHY start time, but see the timing note in 3.2.

Size estimate (INFERENCE, before synthesis): 2 synchronizers of 2 and 1 bits (library `m_vlsit_afifo_sync`, R-032), 2-bit idle register, 3-bit filter counter, 3-bit settle counter, 3 state flags: about 18 flops.

##### 2.2 What happens after the wake (no change needed in the device path)

When SuspendM rises, the PHY restarts CLK. `m_usb2_spd` is still in `DV_SUSP` with its state intact, sees the K (resume, at least 20 ms) or the SE0 (reset, at least 10 ms) on LineState, and leaves suspend by the existing transitions (`DV_RESM`, `DV_RST`). The register command of a host `port_res` drains from the CLK-BUS to CLK-PHY FIFO and starts `HP_RESM` by the existing `w_edge_pres`.

#### 3. Related findings that the plan must decide (found while reading the RTL for this plan)

##### 3.1 G-1: a suspended host port ignores the line (pre-existing, independent of the clock)

`ENUM_ST_HP_SUSP` leaves only on `w_edge_pres` (`rtl/m_usb2_spd.sv` lines 468 to 471). A K from a device doing remote wakeup (REQ-FUNC-019 on the device side, USB 2.0 7.1.7.7) and the SE0 of a disconnect during suspend are not detected, so:
- with the clock running: the remote wake is lost, no event reaches software, and the disconnect is not reported until the port is resumed;
- with option B alone: the line change wakes the PHY, the engine does nothing, the K ends, and the PHY goes back to suspend, so the result is the same.

No test covers host-side remote wakeup (`gen_host_susp_res.py`, `gen_host_l1.py` drive the resume from software only).

##### 3.2 G-2: device reset from suspend may miss TUCHEND with a slow PHY (pre-existing)

The device chirp K lasts 1.6 ms (DEC-009, `LPARA_T_CHIRPK`). UTMI 1.05 allows the PHY 5.6 ms to restart CLK after SuspendM negation, and USB 2.0 requires the device chirp to end no later than 7.0 ms after the reset start (TUCHEND, UTMI 1.05 p. 49): 5.6 + 1.6 = 7.2 ms > 7.0 ms. UTMI 1.05 p. 48 sizes the example with a 1.0 ms chirp. With USB3500 (TSTART at most 3.5 ms) the total is 5.1 ms, which passes; with a PHY that uses the full 5.6 ms it fails. The 0.23 us added by option B does not change this conclusion.

#### 4. Decisions needed

| ID | Question | Options | Recommendation and reason |
|---|---|---|---|
| Q1 | Wake output to the SoC power controller (option D) | A. none now; B. add `o_wake_irq` (CLK-BUS level, "line or software wake while suspended") for a later CLK-BUS gating | **A**: spec 7.4 keeps CLK-BUS running, ASM-016 leaves power gating to the SoC; B can be added later without touching the wake logic |
| Q2 | G-1 host suspended port and line events | A. hardware: K in `HP_SUSP` starts `HP_RESM` (the host drives resume for 20 ms, then `evt_resume`); SE0 longer than 2.5 us gives `HP_OFF` and `evt_disc`; B. event only: a new `irq_raw` bit "remote wake detected", software sets `port_res`; C. out of scope (spec note only) | **A**: the root port answers within the 1 ms that a hub has (USB 2.0 7.1.7.7, TURSM) with no software latency, as EHCI ports do; no CSR change. B needs a workbook change and depends on interrupt latency. C leaves remote wakeup unusable on the host side |
| Q3 | G-2 device chirp length | A. `LPARA_T_CHIRPK` 1.6 ms to 1.2 ms in every case (TUCH at least 1.0 ms, 0.2 ms margin; 5.6 + 1.2 = 6.8 ms); B. 1.2 ms only for a reset that starts in suspend; C. keep 1.6 ms and add the integration rule "PHY clock start at most 5.4 ms" | **A**: one value, no new state, compliant with any UTMI+ PHY. B adds a state for no gain. C excludes compliant PHYs |
| Q4 | Filter and settle lengths | A. fixed `LPARA_` 4 and 4 CLK-BUS cycles; B. a new `PARA_` | **A**: the speed engine filters again after the clock restarts (reset needs 2.5 us of SE0), so this filter only rejects glitches; a parameter adds a configuration with no use case (R-045) |

#### 5. File-by-file changes (after approval)

| File | Change |
|---|---|
| `rtl/m_usb2_utmilp.sv` (new) | module of 2.1, header with DEC-049, CDC-008, BUG-052 |
| `rtl/m_usb2_phyif_utmi.sv` | input `i_wake_aon`; `o_utmi_suspend_n = i_suspend_n \| i_wake_aon`; header |
| `rtl/m_usb2_core.sv` | UTMI+ branch: instance `u_utmilp` (raw `i_utmi_linestate`, `reg_suspend_n` through a new output `o_suspend_n_reg` of `m_usb2_spd`, `w_wake_csr`); connect `i_wake_aon`. `o_suspend_n` of `m_usb2_spd` is combinational outside `PARA_USB2_PIPE_MODE` (line 923), and a synchronizer source must be a flop (BUG-045, `check_sync_src.py`), so the detector reads `reg_suspend_n` |
| `rtl/m_usb2_spd.sv` | new output `o_suspend_n_reg` (= `reg_suspend_n`); Q2-A: `HP_SUSP` exits (filtered K to `HP_RESM`, SE0 longer than 2.5 us to `HP_OFF`); Q3-A: `LPARA_T_CHIRPK` 1200 us; header |
| `rtl/filelist.f`, verification filelists and `env/scripts/build.py` source lists | add `m_usb2_utmilp.sv` |
| `sdc/usb2_clocks.sdc` | false path to the LineState and SuspendM synchronizers of `u_utmilp`; `o_utmi_suspend_n` output from a CLK-BUS flop (same treatment as `o_ulpi_stp`, CDC-007); `check_sdc_objects.py` patterns |
| No CSR change | Q2-A uses existing events; Q2-B would need the workbook and the a8fb7d4 generator flow |

#### 6. Specification updates (detailed, as for DEC-048)

| Section | Update |
|---|---|
| 5 (module table, hierarchy, block diagram) | new block `m_usb2_utmilp`, always on in CLK-BUS; draw.io diagram and SVG regenerated |
| 6.3 | SuspendM paragraph: released by the speed engine or by the always-on wake detector; truth table of 2.1 |
| 7.4 | clock-stop sequence for UTMI+ (wake detector, hand-off, spurious wake), same level of detail as the ULPI paragraph |
| 9 (CDC table) | CDC-008: asynchronous LineState and CLK-PHY SuspendM request to CLK-BUS; CLK-BUS wake flop to the `o_utmi_suspend_n` pin |
| 4 (requirements) | REQ-IF-015: a UTMI+ build shall negate SuspendM on a line change or a software wake while CLK-PHY is stopped (UTMI 1.05 p. 48); Q2-A: host remote-wake and disconnect rows in REQ-FUNC-020 / REQ-FUNC-012; Q3-A: REQ-FUNC-016 chirp length |
| 10 (timing, waveforms) | new waveform: device resume and reset from suspend with CLK-PHY stopped (SuspendM, CLK-PHY, LineState, `o_wake`); new waveform: host remote wake (Q2-A); DEC-009 chirp value |
| 20 | DEC-049 (this design and Q1 to Q4 answers), BUG-052 (FND-015 defect record), SVA-017, TEST-039; FND-015 closed; DEC-009 amended |
| Traceability | REQ-IF-015 and the changed requirements to `m_usb2_utmilp`, `m_usb2_spd`, TEST-039 |

`vlsit_spec_tool.py check` must pass after the edit.

#### 7. Verification plan

| Item | What it proves |
|---|---|
| `t_dir_clkstop` (dev, host) moved from the "open" tier into the regression; checkpoints DCS-DSUSP, DCS-DWAKE, DCS-DRES, DCS-HSUSP, DCS-HWAKE, DCS-HRESK, DCS-HSOF already written | device resume and host `port_res` with CLK-PHY stopped |
| New scenarios in `gen_dir_clkstop.py`: reset from suspend with the clock stopped (chirp ends within 7.0 ms with the model's clock restart set to 5.6 ms); spurious K shorter than the filter (no wake, clock stays stopped); K longer than the filter that ends before the engine reacts (wake, then back to suspend) | hand-off, spurious-wake path, G-2 timing |
| Q2-A: new host scenarios: device remote wake K while the port is suspended (clock running and clock stopped), disconnect during suspend | G-1 |
| Assertion SVA-017 `a_susp_handoff` in the UTMI+ testbenches (regenerated with `gen_axis_tb.py`): `o_wake` falls only when the synchronized engine request is 1 or after a spurious wake, and `o_utmi_suspend_n` has no pulse shorter than one CLK-BUS cycle | glitch-free hand-off |
| Mutants: M35 wake detector output tied to 0; M36 filter removed (`LPARA_UTMILP_FLT` = 0); M37 hand-off clears `o_wake` without waiting for the engine; M38 (Q2-A) `HP_SUSP` K exit removed; M39 (Q3-A) chirp back to 1.6 ms | each check kills its fault |
| Rule check, lint of the four tops, `t_static_lint_classes`, `check_cdc_struct.py` and `check_sync_src.py` (new synchronizers use the library cell), `check_sdc_objects.py` | rule, CDC structure and SDC binding |
| Full regression (one job at a time, R-277), header_check, testcase review, report, vplan, 10 priority waveforms | no regression elsewhere |

Harness gap to close first: the wait operations of the interpreter (`WP`, `WSOF`, polls) count CLK-PHY cycles or bus accesses, which do not measure time while the clock is stopped, and no wait in nanoseconds exists (`env/tb/tb_usb2_utmi_axim.sv`). Add one operation `WN <ns>` to the UTMI+ testbenches (and the generated variants) before writing the spurious-K scenario.

#### 8. Risks and limits

- The ULPI path is not changed. Its device-side wake on a host resume relies on the PHY leaving low power by itself (DEC-004, `m_usb2_ulpilp` uses only `dir`), and the ULPI model does not stop the clock in that case; that is outside this plan and stays as it is.
- CLK-BUS must run during suspend (spec 7.4 already states it). If the SoC later gates CLK-BUS, Q1-B or option C is needed.
- Q3-A changes a timing that every high-speed device test checks. The expected values in the scenarios (DBR-CHIRP windows) change with it; that is a planned change, not a weakened check.
- Option C (fully asynchronous) stays rejected: no glitch filter, a combinational pin-to-pin path through the PHY and harder STA, CDC and DFT sign-off.

#### 9. Rollback

Before the first edit, copies of every changed file go to `archive/rtl_backups/before_utmi_wake/`, as for DEC-048.

#### 10. Approval

Please answer Q1 to Q4 (or "recommended"). After approval: RTL, rule check and lint, specification, verification items of section 7, full regression, mutation, report. Nothing is committed unless you ask.

### C3. Change plan: DMA, flush and completion defects

Source: `review/2026-12-09_dma_abort_change_plan.md`, 186 lines, dated 2026-12-09. Original text kept; headings moved down two levels.

Original title: USB 2.0 controller: DMA, flush and completion defects, change plan

| Item | Value |
|---|---|
| Date | 2026-12-09 |
| Status | APPROVED 2026-12-09 (all four steps) with two changes, see section 11. Baseline RTL: HEAD `4738dde`. |
| Trigger | BUG-054 (abort of a long transmit transfer) |
| Result of the analysis | BUG-054 is one symptom; five more defects share its causes (BUG-055 to BUG-059) |
| Evidence | `review/2026-12-09_dma_repro/` (probes with control cases, `results.txt`), `verification/docs/bugs.md` |
| Author | AI agent; root causes are not confirmed by a human |

#### 1. Defects

| Bug | What happens | Needs an abort? | Builds | Proof |
|---|---|---|---|---|
| BUG-054 | An aborted transfer larger than its region keeps the transmit DMA; other endpoints answer NAK, a host channel sends the aborted data | yes | AXI master | `t_dir_abort_tx` |
| BUG-055 | One IN endpoint that the host does not read blocks every other IN endpoint, **EP0 included**; a slow interrupt OUT channel blocks bulk OUT | **no** | AXI master | probes `hol`, `ep0`, `hhol` |
| BUG-056 | A job withdrawn while it waits is filled later; the endpoint sends the withdrawn data | yes | AXI master | probe `pend` |
| BUG-057 | A host channel sends the data of another channel to its own endpoint | no | AXI master (software rule DEC-008 broken) | probe `horder` |
| BUG-058 | The done flag of a received transfer is set before the data is in memory (367 of 512 bytes missing at the first read) | no | AXI master | probe `rx` |
| BUG-059 | After a flush of a full region the transmit request of the slave window never returns | flush | AXI slave | probe `axs` |

Each probe has a control case that passes on the same build, so the failure is not a scenario error.

#### 2. Root causes

| Cause | Where | Explains |
|---|---|---|
| C1. The transmit fill is one run-to-completion job. `ENUM_ST_T_CRED` waits for room of that one region and never looks at another job; it leaves only when `reg_t_rem` is 0 or on a window error. | `m_usb2_dma.sv:724-779`, `:812-826` | 054, 055 |
| C2. Nothing tells the DMA that a transfer ended: `ep_dis`, `ch_dis`, a halt by STALL or errors, and flush do not touch `reg_job_*` or the running job. Channel halt is known only in CLK-PHY (`m_usb2_host.sv` `w_halt_hit`). | `m_usb2_dma.sv:628`, `:810-826` | 054, 056 |
| C3. A host class has one shared queue without an owner. The DMA fills it in its own order; the host engine reads it for the lowest numbered active channel (`w_head_np`, `w_head_p`). | `m_usb2_host.sv:330-355`, DEC-008 | 057, host part of 054 |
| C4. Flush and data travel on different crossings: flush through the register command FIFO, rows and credit through `m_usb2_cdc_fifo`. The DMA restores credit at the register write, before the FIFO manager flushed; `m_usb2_axs` has no flush input at all. | `m_usb2_dma.sv:628`, `m_usb2_axs.sv:480-488`, `m_usb2_core.sv` `w_fl_tx` | 059, a credit race |
| C5. Completion is decided in CLK-PHY when the packet enters the FIFO, while the memory write happens later in CLK-BUS. Software has no other sign that the DMA is finished with a buffer. | `m_usb2_dev.sv` `w_o_done_hit`, `m_usb2_dma.sv:506` | 058 |

Why a patch of BUG-054 alone is not enough: ending the job on `ep_dis` removes the abort case only. BUG-055 needs no abort at all, and a driver
that never aborts still hits it.

#### 3. Proposed design

##### 3.1 Transmit DMA: one packet per grant, a job per endpoint or channel (C1)

- A job table with one slot per endpoint (device) or channel (host): `live` and `rem[18:0]`. The buffer address and the descriptor pointer
  are already written back to the CSR after every packet, so they need no copy.
- The engine moves **one packet**, writes back, then selects the next slot: EP0 first, then round robin. A slot is eligible only when its
  queue has room for its next packet, so a full region is skipped instead of waited for.
- The selection scans one slot per clock (at most 16 clocks), which avoids 16 parallel comparators.

##### 3.2 Cancel (C2)

| Source | Where seen | Action |
|---|---|---|
| `ep_dis`, `ch_dis` written | CLK-BUS, at once | clear the slot |
| Hardware halt of a channel (STALL, three errors, babble) | CLK-PHY, sent as a new STOP event in the existing event FIFO (event type 2 of 4 is free) | clear the slot |
| `dma_en` = 0 or `core_en` = 0 | CLK-BUS | clear all slots |

The cancel takes effect **at a packet boundary**. A packet that has started is finished and committed: no AXI request is withdrawn, every read
beat is taken, and no half packet stays in a queue. The delay is at most one packet.

##### 3.3 Flush ordered with the data (C4)

1. Software writes `fl_tx` as today.
2. The bus side (DMA, or `m_usb2_axs` in slave builds) cancels the owner of that queue, finishes the packet or burst in progress and sends the
   existing request `OP_FLUSH` **through the request FIFO**, behind all its rows.
3. The FIFO manager flushes and returns a new FLUSHED event (type 3), behind all older credit events.
4. Only then the bus side sets the credit to the region size and `fl_tx` reads 0.

Software rule, unchanged: flush after the endpoint or channel is disabled.

##### 3.4 Host class queue with an owner (C3)

- The DMA fills a class queue for one channel at a time; another channel of that class may start only when the queue is empty again.
- The commit request carries the channel number; the FIFO manager keeps one owner per host queue; the host engine serves the owner instead of
  the lowest index. Zero-length packets and complete-splits need no data and keep today's rule.
- When the owner halts or is disabled, the DMA flushes that queue itself (3.3). Only the owner's data is in it, so nothing else is lost.
- AXI slave builds cannot know which channel software wrote for, so they keep DEC-008.

Remaining limit, stated openly: while the owner is held off by NAK, or a periodic owner waits for its interval, other OUT channels **of the same
class** wait. Software can free them with `ch_dis`. For the periodic queue the DMA queues only one packet at a time to shorten that wait.

##### 3.5 Completion and release of buffers (C5)

- The packet event carries one more flag, "last packet of the transfer" (a spare bit of the event value).
- In AXI master builds with `dma_en` = 1 the done flag of an OUT endpoint or IN channel is set by the DMA after the **last write response** of
  that packet (after the descriptor write-back in scatter-gather mode).
- The `ep_dis` flag and `ch_halt` are set after the DMA has released the buffer: for transmit after the job is cancelled and the packet in
  progress has ended; for receive after the packets of that endpoint already in the receive ring have been written.
- Contract for software: **after done, ep_dis or ch_halt the DMA no longer reads or writes the buffer.**
- Slave builds are unchanged (software moves the data itself).

Found by reading, not reproduced: without 3.5 a packet of a disabled OUT endpoint is written to whatever address the register holds when the
DMA reaches it, so a reprogrammed buffer can receive old data.

#### 4. Alternatives considered

| Topic | Alternative | For | Against | Choice |
|---|---|---|---|---|
| BUG-054 only | End the job on `ep_dis`, `ch_dis`, flush | small | leaves 055 to 059; halt by STALL is not covered | rejected |
| Transmit DMA | One DMA engine per queue | no arbitration | area and AXI arbitration grow with the endpoint count | rejected |
| Host queue | One queue per channel | removes the same-class wait | new CSRs for 16 regions, much more FIFO RAM (a 512 byte packet each), larger FIFO manager | offered as an option |
| Host queue | Drop the queued packet on NAK and fetch it again later | no new RAM | rewind of address, count and descriptor pointer; large change | not proposed |
| BUG-058 | Leave the flags, add a "DMA idle" status bit | smaller | every driver must poll it; the interrupt stays early | rejected |

#### 5. Files and impact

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

#### 6. Order of work and proof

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

#### 7. Why the tests did not find these

Traffic tests arm one transfer at a time or transfers that fit their region, so the DMA never waits. Receive tests wait 600 clocks after done
before they compare memory, including the tests added on 2026-12-08. No test disables, halts or flushes while another endpoint is active.

#### 8. To be checked during the work (not analyzed to the end)

- Receive flush (`fl_rx`) clears the FIFO ring but not the packet event queue of the DMA or of the slave windows.
- Device bus reset and host disconnect do not deactivate armed transfers; the specification should say that software must disable them.

#### 9. Until it is fixed (software workarounds, from code reading except where a probe is named)

| Bug | Workaround |
|---|---|
| 054, 055 | Keep every IN and host OUT transfer small enough to fit its region (control cases of the probes) |
| 056 | Do not disable an endpoint while another transmit transfer is still being fetched |
| 057 | Keep one OUT channel active per class |
| 058 | After done, wait until `u2_epo_dma` or `u2_hc_dma` has advanced past the received data before reading it |
| 059 | After flushing a window region, toggle `core_en` |

#### 10. Decisions needed

1. Approve the plan: all four steps, or which ones.
2. Host OUT queue: owner of the shared queue (recommended) or one queue per channel.
3. Accept that done is set later in AXI master builds (after the memory write).

#### 11. Approved design (2026-12-09) and progress

User decisions: all four steps; host OUT queue organisation is a **parameter option** with a parameter for the queue capacity and a
documented sizing formula; BUG-058 is solved with a **DMA idle status bit that is also a USB interrupt** (done is not delayed).

##### 11.1 Differences from sections 3 and 5 (decided while detailing the design)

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

##### 11.2 Progress

- [x] RTL: dma, fifo, host, axs, core, regs, cfgchk, tops; CSR JSON and regeneration (also BUG-062, BUG-063 and BUG-064, DEC-053 and DEC-054)
- [x] rule check, lint (after the BUG-064 fix: rule check base 423 / work 420 warnings, the only new item PAR-03 twice in `m_usb2_host.sv`; lint of the four tops 0 errors)
- [x] probes fail before / pass after; new directed tests; per-channel build (t_dma_idle, t_dma_abort, t_host_chdis, t_host_chq, t_axs_coreoff, t_swrst, t_ulpi_swrst; build configurations of REQ-PARAM-005, run_builds r0832 PASS)
- [x] specification (DEC-050 to DEC-054, sizing formula, software sequence, TEST-040 to TEST-046, traceability; spec check: only the two older errors R-079 and R-080)
- [ ] full regression, coverage, mutation, report; new constant-bit list (needs approval). NOT DONE (2026-12-09): the first regression on the RTL before BUG-064 had 148 PASS, 1 FAIL (BUG-064), 75 not run (disk below 2 GB); nothing was rerun on the final RTL except the BUG-064 probes and runs r1020-r1029

Found while detailing (to verify with a probe before the fix): in AXI slave builds `m_usb2_axs.p_com_cond` computes the request of a write
window from `region[3:0] + 1`, also for the host regions 30 and 31, so the request of a host OUT window watches a queue that does not exist.

### C4. Reproduction of the DMA findings (BUG-054 to BUG-059)

Source: `review/2026-12-09_dma_repro/README.md`, 28 lines, dated 2026-12-09. Original text kept; headings moved down two levels.

Original title: Reproduction of the DMA findings (BUG-054 to BUG-059)

Run from the `verification` folder. The generators write the scenarios to `verification/tests/ops/` (delete them afterwards).

    python env/scripts/build.py dev_utmi8_axim
    python env/scripts/build.py host_utmi8_axim_ts16
    python ../review/2026-12-09_dma_repro/probe.py <hol|ep0|pend> <ctrl|bug>          (device build)
    python ../review/2026-12-09_dma_repro/probe.py <hhol|horder> <ctrl|bug> ts16      (host build)
    python ../review/2026-12-09_dma_repro/probe_rx.py <wait|now>                      (device build)
    sim/build_<name>/Vtb_usb2_utmi_axim.exe +ops=tests/ops/<case>_<variant>.ops +out=<empty folder>

The receive probe saves `rxdone_<variant>.ops`. The AXI slave probe uses another build and testbench:

    python env/scripts/build.py dev_utmi8_axis
    python ../review/2026-12-09_dma_repro/probe_axs.py <ctrl|bug>
    sim/build_dev_utmi8_axis/Vtb_usb2_axis.exe +ops=tests/ops/axsfl_<variant>.ops +out=<empty folder>

| Probe | Control | Defect case | Bug |
|---|---|---|---|
| hol | IN transfer of EP1 fits its region: EP2 answers with data | EP1 larger than its region and not read: EP2 answers NAK | BUG-055 |
| ep0 | same, EP0 answers | EP0 answers NAK | BUG-055 |
| hhol | slow interrupt OUT channel fits: the bulk channel sends | the bulk channel never sends | BUG-055 |
| pend | queued job withdrawn after it was filled: new data sent | job withdrawn while waiting: data of the withdrawn transfer sent | BUG-056 |
| horder | only channel 0: its data on the bus | channel 1 queued first: channel 0 sends the data of channel 1 | BUG-057 |
| rx | memory checked 600 cycles after done: correct | memory checked when done is read: 367 of 512 bytes missing | BUG-058 |
| axs | flush with no data written: the transmit request returns | flush after the region was filled: `o_dma_req[0]` stays low | BUG-059 |

Raw lines: `results.txt`.

