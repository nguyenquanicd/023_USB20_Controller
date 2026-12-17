# -*- coding: utf-8 -*-
"""Hand-written prose and scores of the 2026-12-17 implementation review (English, then Vietnamese)."""

DATE = '2026-12-17'
BASELINE = 'b4e14d2'

# area id -> (chapter number, chapter title, score, justification, EN paragraph, VI paragraph, PB ids discussed)
AREAS = {
 'application_fit': (3, 'Application fit / Phù hợp ứng dụng', 2,
   'The feature set targets the right products, but three of the four headline use cases (HS host, split behind a hub, FS fallback device) are broken by Blocker-class potential bugs.',
   'The HDS positions the IP as a dual-role USB 2.0 controller for drone flight controllers, camera hosts, LTE modems and similar products (section 1.4). Reading the RTL against those use cases: a device enumerates at high speed, but its full-speed fallback cannot finish an IN transfer with a real PHY (PB-02); a host cannot bring a high-speed device to high speed (PB-34, PB-36), cannot talk to a low-speed device (PB-03) and cannot run periodic split traffic through a hub (PB-22). High-bandwidth isochronous, which the camera case needs, is absent (F-025). The design serves the bring-up scenarios of its own testbench, not yet the stated applications.',
   'HDS định vị IP là bộ điều khiển USB 2.0 dual-role cho flight controller của drone, camera host, LTE modem (mục 1.4). Đối chiếu RTL với các use case đó: device enumerate được ở high-speed, nhưng khi fallback full-speed thì không hoàn tất được IN transfer với PHY thật (PB-02); host không đưa được device high-speed lên high-speed (PB-34, PB-36), không giao tiếp được với device low-speed (PB-03) và không chạy được periodic split qua hub (PB-22). High-bandwidth isochronous mà use case camera cần thì chưa có (F-025). Thiết kế hiện phục vụ các kịch bản bring-up của chính testbench, chưa phục vụ các ứng dụng đã nêu.',
   ['PB-02', 'PB-03', 'PB-22', 'PB-34', 'PB-36']),
 'features': (4, 'Features / Tính năng', 2,
   'Several specified features have no logic: double buffering (DEC-040), periodic budget, UTMI+ level 3 preamble, high-bandwidth isochronous, FS L1.',
   'Feature by feature: double buffering is specified in REQ-FUNC-029 but replaced by a ring scheme in DEC-040, so the dbuf field has no logic (F-010); the periodic bandwidth budget of REQ-FUNC-015 is not implemented (F-015); the UTMI+ level 3 preamble path for low-speed devices behind a full-speed hub is missing (F-019); high-bandwidth isochronous OUT sequencing and the mc/odd_frm controls are absent (F-009, F-025); a full-speed device acknowledges LPM but never enters L1 (PB-11); LPM and split logic stays in builds that disable them (PB-57).',
   'Xét từng tính năng: double buffering được đặc tả trong REQ-FUNC-029 nhưng DEC-040 thay bằng cơ chế ring, nên trường dbuf không có logic (F-010); periodic bandwidth budget của REQ-FUNC-015 chưa được hiện thực (F-015); thiếu đường preamble UTMI+ level 3 cho device low-speed sau hub full-speed (F-019); chưa có xử lý chuỗi high-bandwidth isochronous OUT và các điều khiển mc/odd_frm (F-009, F-025); device full-speed ACK gói LPM nhưng không bao giờ vào L1 (PB-11); logic LPM và split vẫn tồn tại trong các build đã tắt chúng (PB-57).',
   ['PB-11', 'PB-57']),
 'functions': (5, 'Functions and cycle behaviour / Chức năng và hành vi theo chu kỳ', 1,
   'Six Blocker potential bugs (FACT) in time-outs, chirp handshake, periodic split and ULPI wake, plus five open formal counterexamples.',
   'The cycle-level review found six Blocker potential bugs, all shown by the code with a concrete trigger: the full-speed device ACK time-out of 85 CLK-PHY cycles expires before a full-speed ACK can arrive (PB-02); the single host time-out of 160 cycles is shorter than a low-speed SYNC and longer than the high-speed limit (PB-03); a periodic start-split waits for a handshake a hub never sends (PB-22); the host misses device chirps that end before 3 ms and holds SE0 for about 45 ms after its own chirps (PB-34, PB-36); a sleeping ULPI PHY is never woken by line activity (PB-41). Thirty further Major potential bugs cover FIFO integrity (PB-08, PB-13, PB-14), split error handling (PB-25, PB-26), host flow control (PB-20) and more. The five formal counterexamples of 2026-12-16 are also open on this baseline (F-063).',
   'Review ở mức chu kỳ tìm thấy sáu bug tiềm tàng mức Blocker, tất cả đều thể hiện rõ trong code với trigger cụ thể: time-out chờ ACK full-speed của device (85 chu kỳ CLK-PHY) hết trước khi ACK full-speed kịp đến (PB-02); time-out duy nhất 160 chu kỳ của host ngắn hơn SYNC low-speed và dài hơn giới hạn high-speed (PB-03); periodic start-split chờ một handshake mà hub không bao giờ gửi (PB-22); host bỏ lỡ chirp của device kết thúc trước 3 ms và giữ SE0 khoảng 45 ms sau chirp của chính nó (PB-34, PB-36); PHY ULPI đang ngủ không bao giờ được đánh thức bởi hoạt động trên line (PB-41). Ba mươi bug tiềm tàng Major khác liên quan tính toàn vẹn FIFO (PB-08, PB-13, PB-14), xử lý lỗi split (PB-25, PB-26), flow control của host (PB-20) và các điểm khác. Năm counterexample formal ngày 2026-12-16 cũng vẫn mở trên baseline này (F-063).',
   ['PB-02', 'PB-03', 'PB-22', 'PB-34', 'PB-36', 'PB-41', 'PB-08', 'PB-13', 'PB-14', 'PB-20', 'PB-25', 'PB-26']),
 'interfaces': (6, 'Interfaces and protocol / Giao diện và giao thức', 2,
   'Top port lists match the HDS exactly, but the AXI slave cannot release packets over one burst, ULPI ID is inverted and low-power RX CMD decoding is wrong.',
   'The four wrappers match all 121 rows of HDS section 6.2 by name, direction and width; the 511 extra ports reported by the static cross-check belong to the internal generated CSR block (F-056). Protocol behaviour is weaker: the AXI slave read window never releases a packet read in more than one burst and can hang without RLAST (PB-49, PB-50); a descriptor fetched with an AXI error response is used as valid (PB-48); the ULPI ID bit is inverted (PB-39) and RX CMDs are decoded from the low-power data lines (PB-40); the UTMI+ build has no TXReady watchdog (PB-04); the 16-bit UTMI+ response path exceeds the 192 bit-time turnaround (PB-01).',
   'Bốn wrapper khớp đủ 121 dòng của HDS mục 6.2 về tên, hướng và độ rộng; 511 port thừa mà static cross-check báo thuộc về khối CSR sinh tự động bên trong (F-056). Hành vi giao thức yếu hơn: read window của AXI slave không bao giờ release gói được đọc bằng nhiều burst và có thể treo vì thiếu RLAST (PB-49, PB-50); descriptor đọc về với AXI error response vẫn được dùng như hợp lệ (PB-48); bit ID của ULPI bị đảo (PB-39) và RX CMD bị giải mã từ các đường data ở chế độ low power (PB-40); build UTMI+ không có watchdog cho TXReady (PB-04); đường đáp ứng UTMI+ 16-bit vượt turnaround 192 bit time (PB-01).',
   ['PB-01', 'PB-04', 'PB-39', 'PB-40', 'PB-48', 'PB-49', 'PB-50']),
 'clock_reset_cdc': (7, 'Clock, reset and CDC / Clock, reset và CDC', 2,
   'Synchronisers and the BUG-063 soft reset are sound, but no CDC/RDC tool run exists, the generation-tag rule is missing and event ordering across the register crossing can lose an interrupt.',
   'Reset synchronisers assert asynchronously and release synchronously, and the BUG-063 fix resets both sides of the three bus-port FIFOs. The register crossing has no generation-tag check (PB-55), although REQ-REG-003 requires it and DEC-002 waives it (F-043); the summary interrupt bits can reach CLK-BUS before the per-endpoint flags (PB-54); the HDS crossing table no longer matches the RTL (F-045); and no structural CDC or RDC tool has ever been run (F-061). The frame timer runs on CLK-PHY and cannot stay phase-locked if the PHY stops its clock (PB-30).',
   'Các bộ đồng bộ reset assert bất đồng bộ và release đồng bộ, và bản sửa BUG-063 reset cả hai phía của ba FIFO bus-port. Register crossing không có kiểm tra generation tag (PB-55), dù REQ-REG-003 yêu cầu còn DEC-002 lại miễn (F-043); các bit interrupt tổng có thể đến CLK-BUS trước cờ của từng endpoint (PB-54); bảng crossing của HDS không còn khớp RTL (F-045); và chưa từng chạy công cụ CDC hay RDC cấu trúc nào (F-061). Frame timer chạy trên CLK-PHY nên không giữ được phase-lock nếu PHY dừng clock (PB-30).',
   ['PB-30', 'PB-54', 'PB-55']),
 'parameters': (8, 'Parameters and data / Tham số và biểu diễn dữ liệu', 3,
   'Defaults match; cfgchk misses most ranges and rejects two of the HDS delivery configurations.',
   'Every section-8 default matches the RTL and the bank counts derive from NUM_EP, NUM_HC and NUM_DMA_CH. The configuration check misses most ranges (PB-56) and rejects two of the four HDS delivery configurations because of the AXI/UTMI width rule (F-042); pipeline and time-out parameters are missing from the HDS table (F-002, F-046); TSCALE values of 256 and 4096 reduce the microsecond filters to zero (PB-46). Data representation is sound apart from the SOF period and first-frame details of F-024.',
   'Mọi giá trị mặc định ở mục 8 đều khớp RTL và số bank được suy ra từ NUM_EP, NUM_HC, NUM_DMA_CH. Configuration check bỏ sót hầu hết các range (PB-56) và từ chối hai trong bốn cấu hình giao hàng của HDS vì quy tắc độ rộng AXI/UTMI (F-042); các tham số pipeline và time-out không có trong bảng HDS (F-002, F-046); TSCALE 256 và 4096 làm các bộ lọc micro giây về 0 (PB-46). Biểu diễn dữ liệu ổn ngoài các chi tiết về chu kỳ SOF và frame đầu tiên ở F-024.',
   ['PB-46', 'PB-56']),
 'asic_feasibility': (9, 'ASIC feasibility / Khả thi ASIC', 3,
   'Synthesizable with Yosys and FreePDK45 on 2026-12-02 (longest path 43-50 levels), but every implementation artefact predates the final RTL.',
   'Yosys mapped the five configurations to FreePDK45 on 2026-12-02 (29.8 k to 87.7 k cells, longest topological path 43 to 50 levels), so the RTL is synthesizable; there is no latch or multiple-driver finding in the rule check. All of this predates the RTL of 2026-12-09 (F-060), and there is no CDC or RDC run (F-061). Timing closure at CLK-BUS 200 MHz is not assessed: no STA exists.',
   'Yosys đã map năm cấu hình sang FreePDK45 ngày 2026-12-02 (29.8 k đến 87.7 k cell, đường topo dài nhất 43 đến 50 tầng), nên RTL tổng hợp được; rule check không báo latch hay multiple driver. Tất cả các kết quả này có trước RTL ngày 2026-12-09 (F-060), và chưa có lần chạy CDC hay RDC nào (F-061). Timing closure ở CLK-BUS 200 MHz chưa được đánh giá vì không có STA.',
   []),
 'sdc_timing': (10, 'SDC and timing / SDC và timing', 2,
   'The SDC exists but a blanket clock-to-clock max delay masks crossings, the DEC-049 wake path is unconstrained, and no STA was run.',
   'usb2_clocks.sdc defines both clocks and the Gray-pointer exceptions, but its blanket set_max_delay between CLK_PHY and CLK_BUS times every crossing (F-058), and o_utmi_suspend_n now mixes a CLK-BUS register into a CLK_PHY-constrained output (F-059). The files are dated 2026-11-21 and 2026-11-26, before the soft-reset crossings of DEC-053. No STA report exists.',
   'usb2_clocks.sdc định nghĩa cả hai clock và các exception cho Gray pointer, nhưng set_max_delay phủ toàn bộ giữa CLK_PHY và CLK_BUS làm mọi crossing đều được timing (F-058), và o_utmi_suspend_n giờ trộn một thanh ghi CLK-BUS vào output được ràng buộc theo CLK_PHY (F-059). Các file đề ngày 2026-11-21 và 2026-11-26, trước các crossing soft reset của DEC-053. Chưa có báo cáo STA.',
   []),
 'area_power': (11, 'Area and power / Diện tích và công suất', 3,
   'Mapped area exists (stale); unused CSR banks inflate the single-role builds; no power number.',
   'Mapped area (Yosys, FreePDK45 gscl45nm, typical library, 2026-12-02, STALE): 315 036 area units for the dual-role UTMI+/AXI-master top; cell counts 29.8 k (CFG-MIN) to 87.7 k (CFG-DUAL-FULL). Host CSR banks remain in device-only builds and endpoint banks in host-only builds, about 1 288 flip-flops (F-050), and LPM/split logic is not removed by its parameters (PB-57). No power estimate or activity assumption exists.',
   'Diện tích sau mapping (Yosys, FreePDK45 gscl45nm, thư viện typical, 2026-12-02, STALE): 315 036 đơn vị diện tích cho top dual-role UTMI+/AXI-master; số cell từ 29.8 k (CFG-MIN) đến 87.7 k (CFG-DUAL-FULL). Các bank CSR của host vẫn còn trong build chỉ có device và ngược lại, khoảng 1 288 flip-flop (F-050), và logic LPM/split không bị loại bỏ theo tham số (PB-57). Chưa có ước lượng công suất hay giả định activity.',
   ['PB-57']),
 'performance': (12, 'Performance and throughput / Hiệu năng và thông lượng', 3,
   'DMA bandwidth analysis exceeds REQ-PERF-001, but it is not re-measured on the final RTL and the 16-bit turnaround and SOF fit estimates are wrong.',
   'Analysis of the DMA gives about 170 MB/s at CLK-BUS 100 MHz against the 24.576 MB/s goal of REQ-PERF-001, but the last measuring run predates the final RTL. The 16-bit UTMI+ response path takes 9 CLK-PHY cycles to start IN data against a budget of 4 (PB-01); the host "fits before the next SOF" estimate is optimistic, so a SOF can go out late (PB-28); scheduling uses fixed priority where the HDS says rotate (F-016).',
   'Phân tích DMA cho khoảng 170 MB/s ở CLK-BUS 100 MHz so với mục tiêu 24.576 MB/s của REQ-PERF-001, nhưng lần chạy đo gần nhất có trước RTL cuối cùng. Đường đáp ứng UTMI+ 16-bit cần 9 chu kỳ CLK-PHY để bắt đầu IN data trong khi ngân sách là 4 (PB-01); ước lượng "vừa trước SOF kế tiếp" của host quá lạc quan nên SOF có thể bị trễ (PB-28); scheduling dùng priority cố định trong khi HDS nói xoay vòng (F-016).',
   ['PB-01', 'PB-28']),
 'software_ease': (13, 'Software and application ease / Dễ lập trình và ứng dụng', 3,
   'Register model is complete and APB behaviour is correct, but several CSR texts contradict the RTL (mult, stall, sof_en, ch_en).',
   'The register model is generated from one workbook, APB4 behaviour and the w1c/rwi priorities are correct, and xq_free/xq_ovf protect the crossing. A driver written from the CSR text will still fail: the mult encoding differs (PB-09), stall is not cleared by the next SETUP (PB-10), clearing sof_en before suspend breaks the phase-locked SOF (F-017), ch_en clears at arm, not at halt (F-023), and zlp_en depends on an undocumented pkt_cnt rule (F-011).',
   'Register model được sinh từ một workbook duy nhất, hành vi APB4 và độ ưu tiên w1c/rwi đúng, và xq_free/xq_ovf bảo vệ crossing. Tuy vậy driver viết theo mô tả CSR vẫn sẽ lỗi: mã hoá mult khác (PB-09), stall không được xoá bởi SETUP kế tiếp (PB-10), xoá sof_en trước suspend làm hỏng phase-locked SOF (F-017), ch_en bị xoá khi arm chứ không phải khi halt (F-023), và zlp_en phụ thuộc một quy tắc pkt_cnt chưa được ghi lại (F-011).',
   ['PB-09', 'PB-10']),
 'dft': (14, 'DFT / DFT', 2,
   'Test mode overrides the external resets, but scan enable is unused, the FIFO RAM is not bypassed and the reset controller flops are not controllable.',
   'i_dft_test_en makes the raw resets pass through m_usb2_rst, as REQ-DFT-001 asks. However i_dft_scan_en is unused and the FIFO RAM has no bypass or BIST hook (F-047), and the flip-flops inside m_usb2_rst are reset by the un-muxed synchroniser outputs (PB-58). The design has no clock gates, so the clock-gate part of the requirement is moot.',
   'i_dft_test_en cho reset gốc đi thẳng qua m_usb2_rst đúng như REQ-DFT-001. Tuy nhiên i_dft_scan_en không được dùng và FIFO RAM không có bypass hay hook BIST (F-047), và các flip-flop bên trong m_usb2_rst được reset bởi output của synchronizer chưa qua mux (PB-58). Thiết kế không có clock gate nên phần yêu cầu về clock gate không áp dụng.',
   ['PB-58']),
 'security_ras': (15, 'Security and RAS / An toàn và độ tin cậy', 2,
   'RAM parity only flags, a failed descriptor read is used, the AXI error stop is global and PPROT checking can be disabled silently.',
   'Reliability features exist on paper but not in effect: a RAM parity error only sets ram_par and the corrupted packet leaves with a good CRC (PB-12, F-012); a descriptor read with an AXI error response is used and can corrupt memory (PB-48); the AXI error stop is global without an endpoint flag (F-040); PPROT protection is disabled when i_slverr_en = 0 (F-048); over-current in ULPI low power does not clear DrvVbus until a wake (F-032).',
   'Các tính năng tin cậy có trên giấy nhưng chưa có hiệu lực: lỗi parity RAM chỉ set ram_par và gói bị hỏng vẫn đi ra với CRC đúng (PB-12, F-012); descriptor đọc về với AXI error response vẫn được dùng và có thể làm hỏng bộ nhớ (PB-48); việc dừng khi có lỗi AXI là toàn cục, không có cờ theo endpoint (F-040); bảo vệ PPROT bị tắt khi i_slverr_en = 0 (F-048); over-current trong ULPI low power không xoá DrvVbus cho đến khi wake (F-032).',
   ['PB-12', 'PB-48']),
 'verification_quality': (16, 'Verification quality / Chất lượng kiểm chứng', 1,
   'INTEGRITY HOLD, final RTL not regressed, and the PHY/hub models encode the RTL behaviour so the Blockers pass.',
   'The verification report is on INTEGRITY HOLD and the full regression, coverage and mutation were not rerun on the final RTL (F-062). More important, the models agree with the RTL rather than with USB 2.0: the UTMI+ harness has no full-speed or low-speed byte pacing (F-003), the hub model acknowledges periodic start-splits (F-021), the device model chirps at 3.3 ms and never reverts (F-027), and the ULPI model does not hold dir in low power. This is why the six Blockers pass every test. Requirement claims without a real check: REQ-REG-003 (F-044), ULPI ID (F-028), DMA/AXS requirements (F-039), parameters (F-051), interoperability (F-057).',
   'Báo cáo verification đang ở trạng thái INTEGRITY HOLD và full regression, coverage, mutation chưa được chạy lại trên RTL cuối (F-062). Quan trọng hơn, các model đồng ý với RTL chứ không theo USB 2.0: harness UTMI+ không pace byte ở full-speed hay low-speed (F-003), model hub ACK periodic start-split (F-021), model device chirp ở 3.3 ms và không bao giờ revert (F-027), model ULPI không giữ dir trong low power. Đó là lý do sáu Blocker đều pass mọi test. Các yêu cầu được báo pass mà không có kiểm tra thật: REQ-REG-003 (F-044), ULPI ID (F-028), các yêu cầu DMA/AXS (F-039), tham số (F-051), interoperability (F-057).',
   []),
 'documentation': (17, 'Documentation and traceability / Tài liệu và truy vết', 2,
   'Traceability tables exist for all 83 requirements, but FSM sections and several decisions no longer describe the RTL.',
   'Every requirement has a test in section 19 and every matrix row could be filled. The text has drifted: the receive, transmit, speed and DMA FSM sections do not describe the RTL (F-001, F-033, F-034); decisions DEC-007, DEC-008 and DEC-010 are stale (F-008, F-022, F-035); the HDS contradicts itself on double buffering (F-010), on the ULPI wake (F-026) and on the generation tag (F-043).',
   'Mọi yêu cầu đều có test trong mục 19 và mọi dòng của ma trận đều điền được. Tuy nhiên văn bản đã lệch: các mục FSM receive, transmit, speed và DMA không mô tả RTL (F-001, F-033, F-034); các quyết định DEC-007, DEC-008, DEC-010 đã cũ (F-008, F-022, F-035); HDS tự mâu thuẫn về double buffering (F-010), ULPI wake (F-026) và generation tag (F-043).',
   []),
 'integration_effort': (18, 'Integration effort and bring-up / Công sức tích hợp và bring-up', 2,
   'Integration checklist and a TUSB1210 example exist, but ULPI low power, ID and several software flows would fail at bring-up.',
   'Section 14 gives an integration checklist and a worked TUSB1210 example. Bring-up on a real PHY would still meet the ULPI low-power wake (PB-41), the inverted ID (PB-39), the software flow S05 that writes PHY registers the adapter owns (F-031), the automatic release of o_phy_rst_n (F-049) and the missing hardware 10 ms reset recovery (F-029).',
   'Mục 14 có checklist tích hợp và ví dụ TUSB1210. Bring-up trên PHY thật vẫn sẽ gặp vấn đề ULPI low-power wake (PB-41), ID bị đảo (PB-39), software flow S05 ghi vào thanh ghi PHY mà adapter đang quản lý (F-031), o_phy_rst_n tự release (F-049) và thiếu reset recovery 10 ms bằng phần cứng (F-029).',
   ['PB-39', 'PB-41']),
 'market_position': (19, 'Market position / Vị thế thị trường', 3,
   'Not re-researched; the specification review of 2026-11-22 (chapter A3) placed the feature set below commercial dual-role cores that ship xHCI/EHCI-compatible register models.',
   'This review did not repeat the market research. The specification review of 2026-11-22 (review/USB20_REVIEW_ALL.md chapter A3, source and date there) compared the feature set with commercial dual-role USB 2.0 controllers and noted the custom register model, which no existing driver supports (A2 F-013). Nothing in the RTL changes that position; the Blocker defects would have to be closed before any comparison is meaningful.',
   'Review này không lặp lại việc nghiên cứu thị trường. Review đặc tả ngày 2026-11-22 (review/USB20_REVIEW_ALL.md chương A3, nguồn và ngày ghi ở đó) đã so sánh bộ tính năng với các controller USB 2.0 dual-role thương mại và ghi nhận register model tự định nghĩa mà không driver hiện có nào hỗ trợ (A2 F-013). RTL không thay đổi vị thế đó; các lỗi Blocker phải được đóng trước khi mọi so sánh có ý nghĩa.',
   []),
}

SUMMARY_EN = ('The IP is a parameterised dual-role USB 2.0 controller (four wrappers: UTMI+ or ULPI, AXI4 master DMA or '
  'AXI slave windows) with 28 RTL files and 20 751 lines at baseline {b}. Six parallel reviewers read every block against '
  'the 83 requirements of the HDS; {ni} review items were analysed ({ip} pass, {ii} issue, {na} not assessable), '
  '{npb} potential bugs were recorded ({nbl} Blocker, {nmj} Major) and {nf} further findings. The port and parameter '
  'contract matches, and CRC, PID, toggles, APB, crossings and the BUG-050..064 fixes are sound. Six Blocker defects are '
  'shown by the code: full-speed device ACK time-out (PB-02), a single host time-out for all speeds (PB-03), periodic '
  'start-split waiting for a handshake (PB-22), the host chirp window (PB-34, PB-36) and the missing ULPI low-power '
  'wake (PB-41). The testbench models share the same assumptions, so none of these fails a test. Lint, SDC and '
  'synthesis evidence is stale, no CDC or RDC run exists and verification is on INTEGRITY HOLD. Verdict: Not ready. '
  'First actions: fix the six Blockers with tests against standard-timed PHY and hub models, rerun the regression on '
  'the final RTL, and run CDC/RDC and STA.')
SUMMARY_VI = ('IP là bộ điều khiển USB 2.0 dual-role có tham số hoá (bốn wrapper: UTMI+ hoặc ULPI, AXI4 master DMA hoặc '
  'AXI slave window) với 28 file RTL, 20 751 dòng ở baseline {b}. Sáu reviewer song song đã đọc từng khối theo 83 yêu cầu '
  'của HDS; {ni} review item được phân tích ({ip} pass, {ii} issue, {na} không đánh giá được), ghi nhận {npb} bug tiềm '
  'tàng ({nbl} Blocker, {nmj} Major) và {nf} phát hiện khác. Hợp đồng port và tham số khớp, CRC, PID, toggle, APB, '
  'crossing và các bản sửa BUG-050..064 đều ổn. Code cho thấy sáu lỗi Blocker: time-out ACK full-speed của device '
  '(PB-02), một time-out host chung cho mọi tốc độ (PB-03), periodic start-split chờ handshake (PB-22), cửa sổ chirp '
  'của host (PB-34, PB-36) và thiếu cơ chế wake ULPI low-power (PB-41). Các model của testbench có cùng giả định nên '
  'không lỗi nào làm test fail. Bằng chứng lint, SDC, synthesis đã cũ, chưa chạy CDC hay RDC, và verification đang '
  'INTEGRITY HOLD. Kết luận: Not ready. Việc cần làm trước: sửa sáu Blocker kèm test với model PHY và hub đúng timing '
  'chuẩn, chạy lại regression trên RTL cuối, chạy CDC/RDC và STA.')

ACTIONS = [
 ('P0', 'Fix the six Blocker potential bugs (PB-02, PB-03, PB-22, PB-34, PB-36, PB-41) and add standard-timed PHY, hub and device models so that each is caught by a test before the fix', 'RTL + verification', 'PB-02, PB-03, PB-22, PB-34, PB-36, PB-41'),
 ('P0', 'Close the five formal items of 2026-12-16 through the separate fix plan (BUG-065, BUG-066 in progress; spec decisions for items 3 to 5)', 'RTL + specification', 'F-063'),
 ('P0', 'Rerun the full regression, coverage and mutation on the final RTL and lift the INTEGRITY HOLD', 'verification', 'F-062'),
 ('P1', 'Fix the Major FIFO-integrity, AXI slave, descriptor-error and ULPI bugs (PB-08, PB-13, PB-14, PB-48, PB-49, PB-50, PB-39, PB-40)', 'RTL', 'PB-08 .. PB-50'),
 ('P1', 'Fix the Major host split, flow-control and scheduling bugs (PB-20, PB-21, PB-23 .. PB-28) and the device protocol bugs (PB-09 .. PB-12)', 'RTL', 'PB-09 .. PB-28'),
 ('P1', 'Run CDC and RDC tools and an STA; rewrite the clock-to-clock exceptions of the SDC', 'verification + SDC/timing', 'F-058, F-061'),
 ('P1', 'Decide REQ-REG-003 versus DEC-002 and REQ-FUNC-029 versus DEC-040; implement or delete', 'specification', 'F-043, F-010, PB-55'),
 ('P2', 'Rerun lint, the rule check and synthesis on the final RTL; refresh area figures', 'synthesis environment', 'F-060'),
 ('P2', 'Bring the HDS FSM sections, decisions and CSR texts in line with the RTL', 'specification', 'F-001, F-033, F-034, F-017'),
 ('P2', 'Complete m_usb2_cfgchk and gate LPM/split/role logic by parameter', 'RTL', 'PB-56, PB-57, F-042'),
]

LIMITS = [
 'The approved tests T1-T7 ran on an export of commit b4e14d2 with new harness files only (results above, files in review/reference/impl_2026-12-17/tests/). T4, T5 and T7 were run as directed Verilator simulations instead of the proposed SymbiYosys checks: the 3 ms to 50 ms timers are out of reach of a bounded proof at real time. The verification owner still has to rerun the full regression (F-062).',
 'Baseline is commit b4e14d2. rtl/m_usb2_lnkrx.sv and rtl/m_usb2_dma.sv were being edited for BUG-065/BUG-066 during the review; both were read from the baseline.',
 'The generated CSR block (5 601 lines) was sampled per register class, not read line by line.',
 'ULPI response timing (REQ-IF-004), RTL rule compliance (REQ-RTL-001) and the verification environment (REQ-VER-001) could not be decided from the code alone.',
 'Market position was not re-researched; the 2026-11-22 specification review is the source.',
 'Timing closure and power on the final RTL were not assessed: no current STA or power run exists (mapped area was refreshed by T1).',
]

TESTS = [
 'T1 lint (Verilator 5.053, -Wall, -DVLSIT_SYNTHESIS): 0 errors on the four tops; 405 to 430 warnings each, mostly PINCONNECTEMPTY (137), UNUSEDSIGNAL, SELRANGE (77, in the generated CSR block for absent endpoints), WIDTHTRUNC/EXPAND; also CASEOVERLAP at m_usb2_spd.sv:494 (HP_SUSP casez rows 011? and 01?1 overlap, the first wins) and SYNCASYNCNET on the reset synchronisers (expected).',
 'T1 synthesis (Yosys 0.69 + slang, FreePDK45 gscl45nm, project ABC script, SRAM black box): all five configurations build. Cells / area: DUAL-OPT0 90 257 / 339 327, DUAL-PIPE 92 273 / 363 058, HOST-OPT0 53 156 / 201 999, MIN-OPT0 32 724 / 126 111, MIN-PIPE 33 141 / 132 357; 6 to 9 % above the 2026-12-02 run (BUG-050..064 fixes since). F-060 area evidence is refreshed; timing is still not analysed.',
 'T2 (PB-02 CONFIRMED): m_usb2_dev FS bulk IN takes the host ACK only up to 86 CLK after i_tx_done; at 90 CLK and later it cancels the packet. A real FS ACK arrives about 145 CLK after i_tx_done.',
 'T3 (PB-03 CONFIRMED): m_usb2_host accepts the device data start up to about 170 CLK after the IN token at HS, FS and LS alike. HS limit is 102 CLK (816 bit times); a LS answer starts at least about 400 CLK after the token, so every LS IN times out and is retried three times.',
 'T4 (PB-34, PB-36 CONFIRMED): a device chirp from T0+3 us to T0+1.2 ms is not seen and the port is enabled at FS; with the chirp at 3.3 ms the host chirps from 3.30 to 3.95 ms and then holds SE0 for 46 ms before enabling HS, while a device reverts to FS after 3 ms of idle.',
 'T5 (PB-22 CONFIRMED): interrupt IN start-split to a FS device behind a HS hub with no hub handshake: 3 start-splits, 0 complete-splits in 16 microframes, then the channel error event.',
 'T6 (PB-49, PB-50 CONFIRMED): a 128-byte packet read with two 16-beat bursts is never popped and a third burst reads rows 32-47 past it; a 3-row packet read with a 16-beat burst returns 3 beats, no RLAST, and ARREADY stays low.',
 'T7 (PB-14, PB-13, PB-08 CONFIRMED): after fl_rx with two packets queued, one bus OP_POP makes the row count 2032 and free 0; a 66-byte babble into a region with 16 free rows writes its last 2 bytes (F0 F1) into row 0, the head of the unread packet; a transmit flush during an IN followed by the ACK commit makes the queue-2 row count 2032.',
]
