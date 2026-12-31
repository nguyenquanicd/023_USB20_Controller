`timescale 1ns/1ps
// Generic harness for the wrapper m_usb2_top_utmi_axim (block-level plan, section 5). AI-generated candidate (R-117).
// It interprets an operation file produced by the Python scenario generators (sim/tests/gen_*.py): the stimulus and every
// expected value come from that model, which is written from the specification. The harness reads only DUT ports (R-103);
// it never forces or reads internal signals (R-258).
//
// BFMs: usb_phy_bfm (PHY side of UTMI+, 8 or 16 bit, host or device partner), apb_bfm, axi_mem_model.
// Monitors and checkers: packet capture with CRC and PID checks of the standard, response gap measurement, APB protocol,
// AXI master burst rules (a_axim), UTMI transmit rules (a_utmi_tx), interrupt level sampling, watchdog.
module tb_usb2_utmi_axim;
  parameter int ROLE = 0, NUM_EP = 4, NUM_HC = 4, UTMI_W = 8, AXI_DATA_W = 32, FIFO_DEPTH = 1024;
  parameter int SG_EN = 0, LPM_EN = 0, SPLIT_EN = 0, TSCALE = 256, PIPE = 0;
  parameter int HOST_CHQ_EN = 0, HOST_CHQ_WORDS = 128;     // one host OUT queue per channel and its rows
  parameter real T_PHY = (UTMI_W == 16) ? 33.333 : 16.667;     // ns
  localparam int DB = AXI_DATA_W / 8;

  string ops_file, out_dir;
  real   t_bus = 10.0;
  logic clk_phy = 0, clk_bus = 0, rst_n = 0;
  // Negative controls of the oracle audit (2026-11-24, env/scripts/oracle_audit.py), all off by default: the plusarg breaks the
  // DUT side on purpose and a scenario that still passes does not check that aspect. nc_dead: the DUT stays in reset;
  // nc_silent: no packet of the DUT reaches the checks; nc_data: one payload bit of every data packet of the DUT is flipped and
  // the CRC16 recomputed (only a payload comparison can see it); nc_mem: one bit of every AXI write beat is flipped in the memory
  // model. stop1: the run ends at the first failed check.
  bit mem_alias;                    // +mem_alias: addresses above 1 MB alias into the memory model (op WIN checks the upper bits)
  initial mem_alias = $test$plusargs("mem_alias");
  bit nc_dead, nc_silent, nc_data, nc_mem, stop1; int nc_data_n = 0, nc_mem_n = 0, nc_pkt_n = 0;
  initial begin
    nc_dead = $test$plusargs("nc_dead"); nc_silent = $test$plusargs("nc_silent"); nc_data = $test$plusargs("nc_data");
    nc_mem = $test$plusargs("nc_mem"); stop1 = $test$plusargs("stop1");
  end
  logic rst_dut;
  assign rst_dut = rst_n & ~nc_dead;
  // Waveform of one run (2026-11-24): build with --trace (env/scripts/build.py <name> --trace) and run with +vcd; the file is
  // wave.vcd in the run folder (run.py starts the simulator there).
`ifdef VLSIT_TB_TRACE
  // +vcd_from=<ns> starts the dump at that time and +vcd_to=<ns> stops it (a bounded window, R-278).
  initial if ($test$plusargs("vcd")) begin
    longint t_from, t_to;
    if (!$value$plusargs("vcd_from=%d", t_from)) t_from = 0;
    if (!$value$plusargs("vcd_to=%d", t_to)) t_to = 0;
    $dumpfile("wave.vcd");
    if (t_from > 0) begin $dumpoff; #(t_from * 1ns); end
    $dumpvars(0);
    if (t_to > t_from) begin #((t_to - t_from) * 1ns); $dumpoff; end
  end
`endif
  bit pclk_on = 1;                                   // the scenario can stop CLK-PHY (PCLK operation)
  always #(T_PHY / 2.0) if (pclk_on) clk_phy = ~clk_phy;
  // PHY clock model of UTMI+ (REF-006 SuspendM): with PCLKA 1 the PHY stops CLKOUT 8 cycles after SuspendM falls and starts it
  // again 2 us after SuspendM rises (the link must raise SuspendM without CLK-PHY). Review 2026-11-22 F-005.
  bit pclk_auto = 0; int pclk_lo = 0; real pclk_dly = 2000.0;    // PCLKD: restart delay in ns (UTMI 1.05 allows up to 5.6 ms)
  always #(t_bus / 2.0) clk_bus = ~clk_bus;

  // ------------------------------------------------------------------ DUT pins
  logic [15:0] paddr = 0; logic [31:0] pwdata = 0; logic pwrite = 0, penable = 0, psel = 0;
  logic [3:0] pstrb = 4'hF; logic [2:0] pprot = 0; logic pready, pslverr; logic [31:0] prdata;
  logic protect_en = 0, slverr_en = 0, ovrcur_n = 1;
  logic [15:0] utmi_dataout; logic utmi_txvalid, utmi_txvalidh, utmi_txready = 1;
  logic [15:0] utmi_datain = 0; logic utmi_rxvalid = 0, utmi_rxvalidh = 0, utmi_rxactive = 0, utmi_rxerror = 0;
  logic [1:0] utmi_linestate = 2'b01; logic hostdisc = 0, iddig = 1, avalid = 1, bvalid_pin = 1, vbusvalid = 1, sessend = 0;
  logic [1:0] opmode, xcvrsel; logic termsel, suspend_n, db16_8, bs_en, bs_en_h, dppd, dmpd, drvvbus, chrg, dischrg, idpu;
  logic [3:0] awid; logic [31:0] awaddr; logic [7:0] awlen; logic [2:0] awsize; logic [1:0] awburst; logic [3:0] awcache;
  logic [2:0] awprot; logic awvalid, awready; logic [AXI_DATA_W-1:0] wdata; logic [DB-1:0] wstrb; logic wlast, wvalid, wready;
  logic [3:0] bid = 0; logic [1:0] bresp = 0; logic bvalid = 0, bready;
  logic [3:0] arid; logic [31:0] araddr; logic [7:0] arlen; logic [2:0] arsize; logic [1:0] arburst; logic [3:0] arcache;
  logic [2:0] arprot; logic arvalid, arready; logic [3:0] rid = 0; logic [AXI_DATA_W-1:0] rdata = 0; logic [1:0] rresp = 0;
  logic rlast = 0, rvalid = 0, rready; logic int_usb, phy_rst_n, vbus_pwr_en;

  m_usb2_top_utmi_axim #(.PARA_USB2_ROLE(ROLE), .PARA_USB2_NUM_EP(NUM_EP), .PARA_USB2_NUM_HC(NUM_HC), .PARA_USB2_UTMI_W(UTMI_W),
    .PARA_USB2_AXI_DATA_W(AXI_DATA_W), .PARA_USB2_FIFO_DEPTH(FIFO_DEPTH), .PARA_USB2_SG_EN(SG_EN), .PARA_USB2_LPM_EN(LPM_EN),
    .PARA_USB2_SPLIT_EN(SPLIT_EN), .PARA_USB2_TSCALE(TSCALE), .PARA_USB2_PIPE_PHY_IN(PIPE), .PARA_USB2_PIPE_RX(PIPE),
    .PARA_USB2_PIPE_CRC(PIPE), .PARA_USB2_PIPE_XREG(PIPE), .PARA_USB2_PIPE_MODE(PIPE), .PARA_USB2_RAM_1P(PIPE),
    .PARA_USB2_HOST_CHQ_EN(HOST_CHQ_EN), .PARA_USB2_HOST_CHQ_WORDS(HOST_CHQ_WORDS)) dut (
    .i_clk_phy(clk_phy), .i_clk_bus(clk_bus), .i_rst_n_phy(rst_dut), .i_rst_n_bus(rst_dut), .o_phy_rst_n(phy_rst_n),
    .i_apb_paddr(paddr), .i_apb_pwdata(pwdata), .i_apb_pwrite(pwrite), .i_apb_penable(penable), .i_apb_psel(psel),
    .i_apb_pstrb(pstrb), .i_apb_pprot(pprot), .o_apb_pready(pready), .o_apb_pslverr(pslverr), .o_apb_prdata(prdata),
    .i_protect_en(protect_en), .i_slverr_en(slverr_en), .i_ovrcur_n(ovrcur_n), .o_vbus_pwr_en(vbus_pwr_en),
    .i_dft_test_en(1'b0), .i_dft_scan_en(1'b0), .o_int_usb(int_usb),
    .o_utmi_dataout(utmi_dataout), .o_utmi_txvalid(utmi_txvalid), .o_utmi_txvalidh(utmi_txvalidh), .i_utmi_txready(utmi_txready),
    .i_utmi_datain(utmi_datain), .i_utmi_rxvalid(utmi_rxvalid), .i_utmi_rxvalidh(utmi_rxvalidh), .i_utmi_rxactive(utmi_rxactive),
    .i_utmi_rxerror(utmi_rxerror), .i_utmi_linestate(utmi_linestate), .o_utmi_opmode(opmode), .o_utmi_xcvrsel(xcvrsel),
    .o_utmi_termsel(termsel), .o_utmi_suspend_n(suspend_n), .o_utmi_databus16_8(db16_8), .o_utmi_bitstuff_en(bs_en),
    .o_utmi_bitstuff_en_h(bs_en_h), .o_utmi_dppulldown(dppd), .o_utmi_dmpulldown(dmpd), .i_utmi_hostdisc(hostdisc),
    .o_utmi_drvvbus(drvvbus), .o_utmi_chrgvbus(chrg), .o_utmi_dischrgvbus(dischrg), .o_utmi_idpullup(idpu),
    .i_utmi_iddig(iddig), .i_utmi_avalid(avalid), .i_utmi_bvalid(bvalid_pin), .i_utmi_vbusvalid(vbusvalid), .i_utmi_sessend(sessend),
    .o_axim_awid(awid), .o_axim_awaddr(awaddr), .o_axim_awlen(awlen), .o_axim_awsize(awsize), .o_axim_awburst(awburst),
    .o_axim_awcache(awcache), .o_axim_awprot(awprot), .o_axim_awvalid(awvalid), .i_axim_awready(awready),
    .o_axim_wdata(wdata), .o_axim_wstrb(wstrb), .o_axim_wlast(wlast), .o_axim_wvalid(wvalid), .i_axim_wready(wready),
    .i_axim_bid(bid), .i_axim_bresp(bresp), .i_axim_bvalid(bvalid), .o_axim_bready(bready),
    .o_axim_arid(arid), .o_axim_araddr(araddr), .o_axim_arlen(arlen), .o_axim_arsize(arsize), .o_axim_arburst(arburst),
    .o_axim_arcache(arcache), .o_axim_arprot(arprot), .o_axim_arvalid(arvalid), .i_axim_arready(arready),
    .i_axim_rid(rid), .i_axim_rdata(rdata), .i_axim_rresp(rresp), .i_axim_rlast(rlast), .i_axim_rvalid(rvalid),
    .o_axim_rready(rready));

  // ------------------------------------------------------------------ scoring
  int errors = 0, checks = 0, fd_bin;
  // Check census (2026-11-27, audit of false PASS): number of times each scenario line executed a check, printed as CHKEXEC at the
  // end; a check line that never runs cannot fail (UTMILP-LINE keeps this out of the ULPI variants only where it names DUT signals).
  int chk_exec[int];
  task automatic chk(input bit c, input string m);
    checks++;
    chk_exec[line_no] = chk_exec.exists(line_no) ? chk_exec[line_no] + 1 : 1;
    if (!c) begin errors++; $display("FAIL @%0t: %s", $time, m); if (stop1) finish_run(); end
  endtask
  // Functional checkpoint of the scenario (op CHK <id>, R-281/R-286, 2026-11-25): the log records each checkpoint reached and the
  // number of checks it executed; a checkpoint that executed no check fails the run (a vacuous checkpoint is a false PASS).
  string cp_id = ""; int cp_base = 0, cp_n = 0;
  task automatic cp_close();
    if (cp_id != "") begin
      if (checks == cp_base) begin errors++; $display("FAIL @%0t: checkpoint %s executed no check", $time, cp_id); end
      else $display("CHKPT_END %s checks=%0d", cp_id, checks - cp_base);
    end
    cp_id = "";
  endtask
  task automatic a_fail(input string id, input string m);
    errors++; $display("FAIL @%0t: assertion %s: %s", $time, id, m);
  endtask
  int act_utmi_tx = 0, act_axim = 0, act_apb = 0, act_irq = 0;      // assertion activity counters (R-203)

  int aw_hold = 0, ar_hold = 0;                     // op AXH: AWREADY or ARREADY held low for that many CLK-BUS cycles
  // ------------------------------------------------------------------ axi_mem_model (subordinate, 1 MB, errors, backpressure)
  byte unsigned mem [0:1048575];
  int bp_pct = 0; int unsigned lfsr = 32'h1ACEB00C;
  int err_wr_at = -1, err_rd_at = -1, err_code = 2;      // inject an error response on the n-th following burst
  function automatic bit bp_now();
    lfsr = {lfsr[30:0], lfsr[31] ^ lfsr[21] ^ lfsr[1] ^ lfsr[0]};
    return (int'(lfsr % 100) < bp_pct);
  endfunction
  logic [7:0] awlen_q;
  always @(posedge clk_bus) if (awvalid && awready) awlen_q <= awlen;
  typedef enum {WIDLE, WDATA, WRESP} wst_t;
  wst_t wst = WIDLE; logic [31:0] w_addr_q; int w_beats; logic w_err; logic w_stall = 0, r_stall = 0;
  always @(posedge clk_bus) begin if (aw_hold > 0) aw_hold = aw_hold - 1; if (ar_hold > 0) ar_hold = ar_hold - 1; end
  assign awready = (wst == WIDLE) & ~w_stall & (aw_hold == 0);
  assign wready  = (wst == WDATA) & ~w_stall;
  always @(posedge clk_bus) begin
    w_stall <= bp_now();
    if (!rst_n) begin wst <= WIDLE; bvalid <= 1'b0; end      // the AXI partner is reset with the DUT
    else case (wst)
      WIDLE: if (awvalid && awready) begin
        w_addr_q <= awaddr; w_beats <= 0; wst <= WDATA;
        w_err <= (err_wr_at == 0); if (err_wr_at >= 0) err_wr_at <= err_wr_at - 1;
        act_axim++;
        if (awburst != 2'b01) a_fail("a_axim", "write burst is not INCR");
        if (awlen > 8'd15) a_fail("a_axim", "write burst longer than 16 beats");
        if (awsize != 3'($clog2(DB))) a_fail("a_axim", "write beat is not full width");
        if ((awaddr[11:0] + (awlen + 1) * DB) > 4096) a_fail("a_axim", "write burst crosses a 4 KB boundary");
        if (awaddr % DB != 0) a_fail("a_axim", "write address not aligned");
        if (!mem_alias && awaddr + (awlen + 1) * DB > 1048576) a_fail("a_axim", "write outside the memory model");
      end
      WDATA: if (wvalid && wready) begin
        if (!w_err) for (int b = 0; b < DB; b++) if (wstrb[b]) mem[(w_addr_q + b) & 20'hFFFFF] <= wdata[8*b +: 8] ^ ((nc_mem && b == 0) ? 8'h01 : 8'h00);
        if (!w_err && nc_mem && wstrb[0]) nc_mem_n++;
        w_addr_q <= w_addr_q + DB; w_beats <= w_beats + 1;
        if (wlast != (w_beats == int'(awlen_q))) a_fail("a_axim", "WLAST position wrong");
        if (wlast) begin wst <= WRESP; bvalid <= 1'b1; bresp <= w_err ? 2'(err_code) : 2'b00; end
      end
      WRESP: if (bvalid && bready) begin bvalid <= 1'b0; wst <= WIDLE; end
      default: ;
    endcase
  end
  typedef enum {RIDLE, RDATA} rst_t;
  rst_t rstt = RIDLE; logic [31:0] r_addr_q; int r_left; logic r_err;
  assign arready = (rstt == RIDLE) & ~rvalid & (ar_hold == 0);
  always @(posedge clk_bus) begin
    r_stall <= bp_now();
    if (rvalid && rready) begin rvalid <= 1'b0; rlast <= 1'b0; end
    if (!rst_n) begin rstt <= RIDLE; rvalid <= 1'b0; rlast <= 1'b0; end
    else case (rstt)
      RIDLE: if (arvalid && arready) begin
        r_addr_q <= araddr; r_left <= arlen + 1; rstt <= RDATA;
        r_err <= (err_rd_at == 0); if (err_rd_at >= 0) err_rd_at <= err_rd_at - 1;
        act_axim++;
        if (arburst != 2'b01) a_fail("a_axim", "read burst is not INCR");
        if (arlen > 8'd15) a_fail("a_axim", "read burst longer than 16 beats");
        if (arsize != 3'($clog2(DB))) a_fail("a_axim", "read beat is not full width");
        if ((araddr[11:0] + (arlen + 1) * DB) > 4096) a_fail("a_axim", "read burst crosses a 4 KB boundary");
        if (araddr % DB != 0) a_fail("a_axim", "read address not aligned");
        if (!mem_alias && araddr + (arlen + 1) * DB > 1048576) a_fail("a_axim", "read outside the memory model");
      end
      RDATA: if ((!rvalid || rready) && !r_stall) begin
        rvalid <= 1'b1; rresp <= r_err ? 2'(err_code) : 2'b00;
        for (int b = 0; b < DB; b++) rdata[8*b +: 8] <= mem[(r_addr_q + b) & 20'hFFFFF];
        rlast <= (r_left == 1); r_addr_q <= r_addr_q + DB; r_left <= r_left - 1;
        if (r_left == 1) rstt <= RIDLE;
      end
      default: ;
    endcase
  end
  // a_axim_win: no access outside the DMA window once the scenario has enabled the check (REQ-IF-014)
  bit win_on = 0; int win_lo = 0, win_hi = 0, act_win = 0;
  always @(posedge clk_bus) begin
    if (win_on && awvalid && awready) begin act_win++; if (awaddr < win_lo || (awaddr + (awlen + 1) * DB - 1) > win_hi) a_fail("a_axim_win", $sformatf("write burst at %08x outside the window", awaddr)); end
    if (win_on && arvalid && arready) begin act_win++; if (araddr < win_lo || (araddr + (arlen + 1) * DB - 1) > win_hi) a_fail("a_axim_win", $sformatf("read burst at %08x outside the window", araddr)); end
  end
  // a_axim: valid and payload stable until ready
  logic awv_d = 0, arv_d = 0, wv_d = 0, awr_d = 0, arr_d = 0, wr_d = 0; logic [31:0] awa_d, ara_d; logic [AXI_DATA_W-1:0] wd_d;
  logic [14:0] awc_d, arc_d;                        // AxLEN, AxCACHE, AxPROT of the previous cycle (BUG-067)
  always @(posedge clk_bus) begin
    awv_d <= awvalid; awr_d <= awready; awa_d <= awaddr; arv_d <= arvalid; arr_d <= arready; ara_d <= araddr;
    awc_d <= {awlen, awcache, awprot}; arc_d <= {arlen, arcache, arprot};
    wv_d <= wvalid; wr_d <= wready; wd_d <= wdata;
    if (rst_n) begin
      if (awv_d && !awr_d && (!awvalid || awaddr != awa_d)) a_fail("a_axim", "AWVALID or AWADDR changed before AWREADY");
      if (arv_d && !arr_d && (!arvalid || araddr != ara_d)) a_fail("a_axim", "ARVALID or ARADDR changed before ARREADY");
      if (awv_d && !awr_d && awvalid && {awlen, awcache, awprot} != awc_d) a_fail("a_axim", "AWLEN, AWCACHE or AWPROT changed before AWREADY");
      if (arv_d && !arr_d && arvalid && {arlen, arcache, arprot} != arc_d) a_fail("a_axim", "ARLEN, ARCACHE or ARPROT changed before ARREADY");
      if (wv_d && !wr_d && (!wvalid || wdata != wd_d)) a_fail("a_axim", "WVALID or WDATA changed before WREADY");
    end
  end

  // ------------------------------------------------------------------ apb_bfm with protocol checks (a_apb)
  logic [31:0] apb_rdata; logic apb_err;
  task automatic apb_xfer(input bit wr, input [15:0] a, input [31:0] d, input [3:0] strb, input [2:0] prot);
    int w; w = 0;
    @(posedge clk_bus); paddr <= a; pwdata <= d; pwrite <= wr; pstrb <= wr ? strb : 4'h0; pprot <= prot; psel <= 1; penable <= 0;
    @(posedge clk_bus); penable <= 1;
    do begin @(posedge clk_bus); w++; if (w > 200) begin a_fail("a_apb", "no PREADY within 200 cycles"); break; end end while (!pready);
    apb_rdata = prdata; apb_err = pslverr; act_apb++;
    psel <= 0; penable <= 0; pwrite <= 0;
  endtask

  // ------------------------------------------------------------------ usb_phy_bfm: packets to the DUT (receive path of the link)
  function automatic [4:0] crc5_field(input [18:0] v, input int n);      // USB 2.0 8.3.5.1, field in token-word bit order
    logic [4:0] r; logic x; r = 5'h1F;
    for (int i = 0; i < n; i++) begin x = v[i] ^ r[4]; r = {r[3:0], 1'b0}; if (x) r = r ^ 5'b00101; end
    for (int i = 0; i < 5; i++) crc5_field[i] = ~r[4-i];
  endfunction
  function automatic [15:0] crc16_rem(input byte unsigned d[], input int n);   // USB 2.0 8.3.5.2, remainder (not inverted)
    logic [15:0] r; logic x; r = 16'hFFFF;
    for (int k = 0; k < n; k++) for (int i = 0; i < 8; i++) begin x = d[k][i] ^ r[15]; r = {r[14:0], 1'b0}; if (x) r = r ^ 16'h8005; end
    return r;
  endfunction
  function automatic [7:0] pidb(input [3:0] p); return {~p, p}; endfunction
  realtime t_rx_end = 0;
  int ipg = 2;                                      // idle cycles after a BFM packet before the task returns
  // Keep-alive of a high-speed host partner: an SOF token is sent when the bus has been free for sof_period cycles
  // during an idle or poll operation, so that the device does not see 3 ms of idle (scaled by TSCALE).
  bit sof_dbg = 0;
  initial sof_dbg = $test$plusargs("sofdbg");
  bit sofgen = 0, bus_free = 0, busy_sof = 0; int sof_period = 300, idle_cnt = 0, sof_num = 0, sof_sent = 0;
  task automatic phy_send(input byte unsigned b[], input int n, input int rxerr_at);
    wait (!busy_sof); idle_cnt = 0;
    phy_send_raw(b, n, rxerr_at);
    idle_cnt = 0;
  endtask
  // Serial PHY model for full and low speed (op FSP, BUG-093): the packets of both sides take their real time on the line.
  // LineState shows SYNC, the NRZI data with stuffed bits, the EOP (2 bit times of SE0) and J; TXReady is given once per byte.
  // a_fs_gap: TXValid rises only after the EOP of the last packet of any side and at least 2 bit times of J (USB 2.0 7.1.18).
  int fsp = 0, fsp_turn = 2, fsp_ones = 0, fsp_n = 0; real fsp_bt = 5.0, fsp_acc = 0.0, fsp_min = 1e9, fsp_max = 0.0;
  logic [1:0] fsp_q [$]; logic [1:0] fsp_last = 2'b01; bit fsp_own = 0, fsp_ka = 0, fsp_txv = 0, fsp_rx = 0, fsp_resp = 0; realtime fsp_tj = 0;
  function automatic logic [1:0] fsp_j(); return (fsp == 2) ? 2'b10 : 2'b01; endfunction
  task automatic fsp_bits(input logic [7:0] v);
    for (int i = 0; i < 8; i++) begin
      if (!v[i]) begin fsp_last = ~fsp_last; fsp_ones = 0; end else fsp_ones++;
      fsp_q.push_back(fsp_last);
      if (fsp_ones == 6) begin fsp_last = ~fsp_last; fsp_ones = 0; fsp_q.push_back(fsp_last); end
    end
  endtask
  task automatic fsp_eop(); fsp_q.push_back(2'b00); fsp_q.push_back(2'b00); fsp_q.push_back(fsp_j()); fsp_last = fsp_j(); fsp_ones = 0; endtask
  always @(posedge clk_phy) if (fsp != 0) begin
    if (utmi_txvalid && !fsp_txv) begin
      real g; g = (fsp_own || fsp_q.size() != 0) ? -1.0 : ($realtime - fsp_tj) / T_PHY / fsp_bt;     // bit times of J before TXValid
      fsp_n++; if (g < fsp_min) fsp_min = g;
      if (fsp_resp && utmi_dataout[1] && g > fsp_max) fsp_max = g;               // handshake or data: a response, not a new token
      $display("FSP @%0t: TXValid %0.2f bit times after the EOP, %s", $time, g, fsp_resp ? "after a received packet" : "after an own packet");
      if (g < 2.0) a_fail("a_fs_gap", (g < 0.0) ? "TXValid rises before the EOP of the last packet is finished" :
                                       $sformatf("TXValid rises %0.2f bit times after the EOP, at least 2 are needed", g));
      fsp_own = 1; fsp_ka = 0; fsp_resp = 0;
    end
    if (utmi_txvalid && utmi_txready) begin
      if (!fsp_txv && fsp == 2 && utmi_dataout[7:0] == 8'hA5) fsp_ka = 1;                              // low speed: SOF is the keep-alive EOP
      if (!fsp_ka) begin
        if (!fsp_txv) fsp_bits(8'h80);
        fsp_bits(utmi_dataout[7:0]); if (UTMI_W == 16 && utmi_txvalidh) fsp_bits(utmi_dataout[15:8]);
      end
    end
    if (fsp_txv && !utmi_txvalid) fsp_eop();
    fsp_txv = utmi_txvalid;
    fsp_acc += 1.0;
    if (fsp_acc >= fsp_bt) begin
      fsp_acc -= fsp_bt;
      if (fsp_q.size() != 0) begin
        logic [1:0] x; x = fsp_q.pop_front();
        if (utmi_linestate == 2'b00 && x == fsp_j()) begin fsp_tj = $realtime; if (!utmi_txvalid) fsp_own = 0; end
        utmi_linestate <= x;
      end
    end
  end
  task automatic fsp_send(input byte unsigned b[], input int n, input int rxerr_at);
    int left[];
    left = new[n]; while (fsp_own || fsp_q.size() != 0) @(posedge clk_phy);
    repeat (int'(fsp_turn * fsp_bt)) @(posedge clk_phy);
    fsp_bits(8'h80);
    for (int i = 0; i < n; i++) begin fsp_bits(b[i]); left[i] = fsp_q.size(); end
    fsp_eop(); foreach (left[i]) left[i] = fsp_q.size() - left[i];
    while (fsp_q.size() > left[0] + 8) @(posedge clk_phy);
    utmi_rxactive <= 1;
    for (int i = 0; i < n; i += (UTMI_W / 8)) begin
      int e; e = (UTMI_W == 16 && i + 1 < n) ? i + 1 : i;
      while (fsp_q.size() > left[e]) @(posedge clk_phy);
      utmi_datain <= {(e > i) ? b[e] : 8'h00, b[i]}; utmi_rxvalid <= 1; utmi_rxvalidh <= (e > i); utmi_rxerror <= (rxerr_at == i || rxerr_at == e);
      @(posedge clk_phy); utmi_rxvalid <= 0; utmi_rxvalidh <= 0; utmi_rxerror <= 0;
    end
    while (fsp_q.size() != 0) @(posedge clk_phy);
    utmi_rxactive <= 0; t_rx_end = $realtime; fsp_resp = 1;
    repeat (ipg) @(posedge clk_phy);
  endtask
  task automatic phy_send_raw(input byte unsigned b[], input int n, input int rxerr_at);
    if (fsp != 0) begin fsp_send(b, n, rxerr_at); return; end
    @(posedge clk_phy); utmi_rxactive <= 1;
    if (UTMI_W == 8) begin
      for (int i = 0; i < n; i++) begin
        utmi_datain <= {8'h00, b[i]}; utmi_rxvalid <= 1; utmi_rxerror <= (i == rxerr_at); @(posedge clk_phy);
      end
    end else begin
      for (int i = 0; i < n; i += 2) begin
        utmi_datain <= {(i + 1 < n) ? b[i+1] : 8'h00, b[i]}; utmi_rxvalid <= 1; utmi_rxvalidh <= (i + 1 < n);
        utmi_rxerror <= (i == rxerr_at) || (i + 1 == rxerr_at); @(posedge clk_phy);
      end
    end
    utmi_rxvalid <= 0; utmi_rxvalidh <= 0; utmi_rxerror <= 0;
    @(posedge clk_phy); utmi_rxactive <= 0; t_rx_end = $realtime;
    repeat (ipg) @(posedge clk_phy);
  endtask

  always @(posedge clk_phy) begin
    if (sofgen && bus_free && !busy_sof && !utmi_txvalid) begin
      idle_cnt++;
      if (idle_cnt >= sof_period) begin
        byte unsigned sb[]; logic [18:0] sf;
        busy_sof = 1; sf = 19'(sof_num[10:0]); sb = new[3]; sb[0] = pidb(4'h5); sb[1] = sf[7:0]; sb[2] = {crc5_field(sf, 11), sf[10:8]};
        phy_send_raw(sb, 3, -1); sof_num++; sof_sent++; idle_cnt = 0; busy_sof = 0;
      end
    end
  end

  always @(posedge clk_phy) if (pclk_auto && rst_n && !suspend_n) begin pclk_lo++; if (pclk_lo >= 8) pclk_on = 0; end else pclk_lo = 0;
  always @(posedge suspend_n) if (pclk_auto && !pclk_on) begin #(pclk_dly); pclk_on = 1; end
  // UTMILP-BEGIN a_susp_handoff (SVA-017, DEC-049): the wake request of the always-on m_usb2_utmilp falls only when the
  // synchronized engine request is 1 (hand-off) or, after a line wake, when the line is back at the stored idle value
  // (spurious wake); o_utmi_suspend_n has no pulse shorter than one CLK-BUS period.
  int act_handoff = 0, act_spur = 0, act_wake = 0; realtime sn_t = 0;
  always @(posedge clk_bus) if (rst_n) begin
    if (!dut.u_core.gen_utmi.u_utmilp.reg_wake && dut.u_core.gen_utmi.u_utmilp.w_wake_nxt) act_wake++;
    if (dut.u_core.gen_utmi.u_utmilp.reg_wake && !dut.u_core.gen_utmi.u_utmilp.w_wake_nxt) begin
      if (dut.u_core.gen_utmi.u_utmilp.w_susp_n_sync) act_handoff++;
      else if (dut.u_core.gen_utmi.u_utmilp.reg_wake_line &&
               dut.u_core.gen_utmi.u_utmilp.w_ls_sync == dut.u_core.gen_utmi.u_utmilp.reg_idle) act_spur++;
      else a_fail("a_susp_handoff", "wake request released while the engine is suspended and the line is not idle");
    end
  end
  always @(suspend_n) if (rst_n && $realtime > 0) begin
    if (sn_t > 0 && ($realtime - sn_t) < t_bus) a_fail("a_susp_handoff", $sformatf("o_utmi_suspend_n pulse of %0.1f ns", $realtime - sn_t));
    sn_t = $realtime;
  end
  // UTMILP-END

  // ------------------------------------------------------------------ mon_usb: packets from the DUT (transmit path of the link)
  byte unsigned cap [0:4194303]; int cap_n = 0;
  byte unsigned q_pkt [$][]; realtime q_t0 [$]; int q_gap [$];
  int sof_cnt = 0; realtime sof_t_last = 0; real sof_min = 1e12, sof_max = 0; int sof_fn = -1, sof_seq_err = 0, sof_wrap = 0, sof_mark = 0, sof_mk2 = 0, sof_base = 0; bit keep_sof = 0; realtime sof_tref = 0, sof_tfirst = 0, t_mark = 0; bit sof_want = 0;
  logic txv_d = 0; realtime t_tx_start, t_tx_end = 0; int gap_cyc; int txready_low = 0;
  always @(posedge clk_phy) begin
    txv_d <= utmi_txvalid;
    if (fsp != 0) utmi_txready <= (fsp_q.size() <= 8) && !(fsp_own && !utmi_txvalid);
    else utmi_txready <= (txready_low == 0) ? 1'b1 : (($urandom_range(0, 99) < txready_low) ? 1'b0 : 1'b1);
    if (utmi_txvalid && !txv_d) begin
      t_tx_start = $realtime; cap_n = 0;
      // gap to the end of the last received packet; without one, 100000 plus the gap to the end of the previous own packet (GAPB)
      gap_cyc = (t_rx_end > 0) ? int'(($realtime - t_rx_end) / T_PHY + 0.5) : ((t_tx_end > 0) ? 100000 + int'(($realtime - t_tx_end) / T_PHY + 0.5) : -1);
      if (utmi_rxactive) a_fail("a_utmi_tx", "transmit started while RXActive is high");
    end
    if (utmi_txvalid && utmi_txready) begin
      act_utmi_tx++;
      cap[cap_n] = utmi_dataout[7:0]; cap_n++;
      if (UTMI_W == 16 && utmi_txvalidh) begin cap[cap_n] = utmi_dataout[15:8]; cap_n++; end
    end
    if (!utmi_txvalid && txv_d) begin
      byte unsigned p[]; p = new[cap_n]; for (int i = 0; i < cap_n; i++) p[i] = cap[i];
      if (cap_n >= 3 && cap[0] == pidb(4'h5) && !keep_sof) begin            // SOF: checked here, not queued
        int fn; fn = {cap[2][2:0], cap[1]};
        if (crc5_field(19'(fn), 11) != cap[2][7:3]) begin errors++; $display("FAIL @%0t: SOF CRC5 wrong", $time); end
        if (sof_t_last > 0) begin
          real dt; dt = $realtime - sof_t_last; if (dt < sof_min) sof_min = dt; if (dt > sof_max) sof_max = dt;
        end
        // frame number sequence: the same number (the eight microframes of a frame) or the next one, modulo 2048
        if (sof_fn >= 0 && fn != sof_fn) begin
          if (fn == ((sof_fn + 1) & 11'h7FF)) begin if (sof_fn == 2047) sof_wrap++; end else sof_seq_err++;
        end
        if (sof_want) begin sof_tfirst = $realtime; sof_want = 0; end
        sof_t_last = $realtime; sof_cnt++; sof_fn = fn;
        if (sof_dbg) $display("SOF @%0t fn=%0d", $time, fn);
      end else begin
        if (nc_data && cap_n >= 4 && (cap[0] == pidb(4'h3) || cap[0] == pidb(4'hB) || cap[0] == pidb(4'h7) || cap[0] == pidb(4'hF))) begin
          byte unsigned pl[]; logic [15:0] c; pl = new[cap_n - 3]; p[1] = p[1] ^ 8'h01;
          for (int i = 0; i < cap_n - 3; i++) pl[i] = p[1 + i];
          c = ~crc16_rem(pl, cap_n - 3);
          for (int i = 0; i < 8; i++) begin p[cap_n - 2][i] = c[15 - i]; p[cap_n - 1][i] = c[7 - i]; end
          nc_data_n++;
        end
        nc_pkt_n++;
        if (!nc_silent) begin q_pkt.push_back(p); q_t0.push_back(t_tx_start); q_gap.push_back(gap_cyc); end
      end
      t_rx_end = 0; t_tx_end = $realtime;
    end
  end
  // a_utmi_tx: data stable while TXValid is high and TXReady is low
  logic [15:0] txd_d; logic txr_d = 1;
  always @(posedge clk_phy) begin
    txd_d <= utmi_dataout; txr_d <= utmi_txready;
    if (rst_n && txv_d && !txr_d && utmi_txvalid && utmi_dataout != txd_d) a_fail("a_utmi_tx", "data changed while TXReady was low");
  end
  // a_utmi_w16: the width pins follow PARA_USB2_UTMI_W (REQ-IF-002); a_utmi_mode: the mode pins change only while no packet is on
  // the bus (REQ-IF-012); a_irq_level: o_int_usb is the registered OR of the enabled status bits (REQ-IF-008)
  int act_utmi_w16 = 0, act_utmi_mode = 0, act_irq_lvl = 0;
  logic [1:0] opm_d = 0, xcv_d = 0; logic term_d = 0, dppd_d = 0, dmpd_d = 0; logic irq_exp = 0;
  always @(posedge clk_phy) if (rst_n) begin
    act_utmi_w16++; act_utmi_mode++;
    if (!$isunknown(db16_8) && db16_8 !== (UTMI_W == 16)) a_fail("a_utmi_w16", "UTMI+ data bus width pin does not follow PARA_USB2_UTMI_W");
    if (UTMI_W == 8 && utmi_txvalidh === 1'b1) a_fail("a_utmi_w16", "TXValidH high in 8-bit mode");
    if (utmi_txvalidh === 1'b1 && utmi_txvalid !== 1'b1) a_fail("a_utmi_w16", "TXValidH high without TXValid");
    if ((opmode !== opm_d || xcvrsel !== xcv_d || termsel !== term_d || dppd !== dppd_d || dmpd !== dmpd_d) && (utmi_txvalid === 1'b1 || utmi_rxactive))
      a_fail("a_utmi_mode", $sformatf("mode pins changed while a packet was on the bus: opmode %0d->%0d xcvr %0d->%0d term %0d->%0d pd %0d%0d->%0d%0d txvalid=%0b rxactive=%0b", opm_d, opmode, xcv_d, xcvrsel, term_d, termsel, dppd_d, dmpd_d, dppd, dmpd, utmi_txvalid, utmi_rxactive));
    opm_d <= opmode; xcv_d <= xcvrsel; term_d <= termsel; dppd_d <= dppd; dmpd_d <= dmpd;
  end
  // a_phy_row (2026-11-25, DEC-048): XcvrSelect, TermSelect, OpMode and the pull-downs always form a defined row of ULPI 1.1
  // Table 40 (reproduced in the Microchip USB3320 data sheet DS00001792E Table 5-1; the USB3500 UTMI+ data sheet has the same rows):
  // OpMode 11b never; while SuspendM is low only a suspend row (full- or low-speed transceiver, TermSelect 1, OpMode 00b). The
  // device row 00/0/10 (Test_J/Test_K of a device, USB 2.0 7.1.20) is accepted although the table lists it for the host only.
  int act_phy_row = 0, phy_row_wait = 0;
  // Line-state model of op LSR (2026-11-25): while ls_auto is set the line follows the PHY row like the resistor network does:
  // SE0 under the host high-speed terminations, otherwise the idle state of the attached device (ls_dev 1: pull-up on D+ = J,
  // 2: pull-up on D- = K in full-speed terms); op LS hands the line back to the scenario.
  bit ls_auto = 0; int ls_dev = 1;
  always @(posedge clk_phy) if (ls_auto)
    utmi_linestate <= (xcvrsel == 2'b00 && !termsel && opmode != 2'b01 && dppd && dmpd) ? 2'b00 : ((ls_dev == 2) ? 2'b10 : 2'b01);
  function automatic bit phy_row_ok(logic [1:0] x, logic t, logic [1:0] o, logic pdp, logic pdm, logic sn);
    if (o == 2'b01) return 1'b1;                                   // tri-state drivers (non-driving), any setting
    if (o == 2'b11 || pdp != pdm) return 1'b0;
    if (!sn) return (x == 2'b01 || x == 2'b10) && t && (o == 2'b00);
    if (pdp) return (x == 2'b00 && !t) || (x[0] && t && o == 2'b00) || (x == 2'b01 && t && o == 2'b10) || (x == 2'b10 && t) ||
                    (x == 2'b01 && !t && o == 2'b00);                // host rows; the last one is power-up
    return (x == 2'b00 && t && o == 2'b10) || (x == 2'b00 && !t) || ((x == 2'b01 || x == 2'b10) && t);   // peripheral rows
  endfunction
  always @(posedge clk_phy) begin
    if (!rst_n) phy_row_wait <= 0;
    else if (phy_row_wait < 8) phy_row_wait <= phy_row_wait + 1;     // the mode registers load in the first cycles after reset
    else if (!$isunknown({xcvrsel, termsel, opmode, dppd, dmpd, suspend_n})) begin
      act_phy_row++;
      if (!phy_row_ok(xcvrsel, termsel, opmode, dppd, dmpd, suspend_n))
        a_fail("a_phy_row", $sformatf("undefined PHY row xcvr %b term %b opmode %b pd %b%b suspend_n %b", xcvrsel, termsel, opmode, dppd, dmpd, suspend_n));
    end
  end
  always @(posedge clk_bus) if (rst_n) begin
    act_irq_lvl++;
    if (int_usb !== irq_exp) a_fail("a_irq_level", "o_int_usb is not the registered OR of the enabled status bits");
    irq_exp <= |(dut.u_core.u_regs.u_irq.i_raw & dut.u_core.u_regs.u_irq.i_en);
  end else irq_exp <= 1'b0;
  int last_gap = -1;
  // Expected OUT packets of up to 16 host channels (QD, XQ, QE): one queue per channel, so the order is checked inside a channel
  // and not between the channels, which the DMA serves round robin (DEC-050)
  byte unsigned xq_dat [0:15][0:7][0:1023]; int xq_ep [0:15][0:7], xq_pid [0:15][0:7], xq_len [0:15][0:7];
  int xq_wr [0:15] = '{default: 0}, xq_rd [0:15] = '{default: 0};

  task automatic get_pkt(input int tmo, output bit got, output byte unsigned p[]);
    int t; t = 0; got = 0;
    while (q_pkt.size() == 0 && t < tmo) begin @(posedge clk_phy); t++; end
    if (q_pkt.size() != 0) begin p = q_pkt.pop_front(); void'(q_t0.pop_front()); last_gap = q_gap.pop_front(); got = 1; end
  endtask

  // chk_irq: sampled interrupt output for the IRQ operation
  // chk_watchdog
  longint wd_limit = 64'd4_000_000_000;      // ns
  initial begin
    forever begin #1000000; if ($time > wd_limit) begin errors++; $display("FAIL @%0t: watchdog timeout", $time); finish_run(); end end
  end

  // ------------------------------------------------------------------ operation interpreter
  int fd; string op; int line_no = 0;
  bit finished = 0;
  task automatic finish_run();
    if (finished) return;
    finished = 1;
    cp_close();
    if (q_pkt.size() != 0) begin errors++; $display("FAIL: %0d unexpected packet(s) from the DUT left at the end", q_pkt.size()); end
    $fdisplay(fd_bin, "#activity a_utmi_tx=%0d a_axim=%0d a_apb=%0d sof=%0d", act_utmi_tx, act_axim, act_apb, sof_cnt);
    $fclose(fd_bin);
    $display("ACTIVITY2 a_utmi_w16=%0d a_utmi_mode=%0d a_irq_level=%0d", act_utmi_w16, act_utmi_mode, act_irq_lvl); $display("ACTIVITY a_utmi_tx=%0d a_axim=%0d a_apb=%0d sof_cnt=%0d sof_min_ns=%0.1f sof_max_ns=%0.1f", act_utmi_tx, act_axim, act_apb, sof_cnt, sof_min, sof_max);
    if (nc_dead || nc_silent || nc_data || nc_mem) $display("NC dead=%0d silent=%0d data=%0d mem=%0d dut_packets=%0d data_flips=%0d mem_flips=%0d", nc_dead, nc_silent, nc_data, nc_mem, nc_pkt_n, nc_data_n, nc_mem_n);
    $display("PHY_ROW a_phy_row_cycles=%0d", act_phy_row);
    $display("UTMILP a_susp_handoff wakes=%0d handoffs=%0d spurious=%0d", act_wake, act_handoff, act_spur);   // UTMILP-LINE
    begin string cs = ""; foreach (chk_exec[ln]) cs = {cs, $sformatf(" %0d:%0d", ln, chk_exec[ln])}; $display("CHKEXEC%s", cs); end
    $display("CHECKPOINTS reached=%0d", cp_n);
    $display("RESULT %s checks=%0d errors=%0d", (errors == 0 && checks > 0) ? "PASS" : "FAIL", checks, errors);
    $finish;
  endtask
  function automatic int rdi(); int v; void'($fscanf(fd, "%h", v)); return v; endfunction

  initial begin
    byte unsigned b[]; byte unsigned p[]; bit got; int n, a, d, m, t, pid, k; string s; logic [15:0] c16; logic [18:0] f;
    if (!$value$plusargs("ops=%s", ops_file)) begin $display("FAIL: +ops missing"); $finish; end
    if (!$value$plusargs("out=%s", out_dir)) out_dir = ".";
    fd = $fopen(ops_file, "r"); if (fd == 0) begin $display("FAIL: cannot open %s", ops_file); $finish; end
    fd_bin = $fopen({out_dir, "/bins.txt"}, "w");
    for (int i = 0; i < 1048576; i++) mem[i] = 8'h00;
    repeat (8) @(posedge clk_bus); rst_n = 1; repeat (20) @(posedge clk_bus);
    while ($fscanf(fd, "%s", op) == 1) begin
      line_no++;
      case (op)
        "#": begin void'($fgets(s, fd)); end
        "W": begin a = rdi(); d = rdi(); apb_xfer(1, a[15:0], d, 4'hF, 3'd0); end
        "WS": begin a = rdi(); d = rdi(); m = rdi(); t = rdi(); k = rdi();           // write with strobe, prot, expected error
          apb_xfer(1, a[15:0], d, m[3:0], t[2:0]); chk(apb_err == k[0], $sformatf("line %0d: PSLVERR %b expected %b (write %04x)", line_no, apb_err, k[0], a)); end
        "R": begin a = rdi(); d = rdi(); m = rdi(); apb_xfer(0, a[15:0], 0, 4'h0, 3'd0);
          chk((apb_rdata & m) == (d & m), $sformatf("line %0d: read %04x = %08x expected %08x mask %08x", line_no, a, apb_rdata, d, m)); end
        "RANY": begin a = rdi(); m = rdi(); apb_xfer(0, a[15:0], 0, 4'h0, 3'd0);          // read: at least one bit of the mask is 1
          chk((apb_rdata & m) != 0, $sformatf("line %0d: read %04x = %08x has none of the bits %08x", line_no, a, apb_rdata, m)); end
        "RS": begin a = rdi(); d = rdi(); m = rdi(); t = rdi(); k = rdi();            // read with prot and expected error
          apb_xfer(0, a[15:0], 0, 4'h0, t[2:0]); chk(apb_err == k[0], $sformatf("line %0d: PSLVERR %b expected %b (read %04x)", line_no, apb_err, k[0], a));
          if (!k[0]) chk((apb_rdata & m) == (d & m), $sformatf("line %0d: read %04x = %08x expected %08x", line_no, a, apb_rdata, d)); end
        "P": begin a = rdi(); d = rdi(); m = rdi(); t = rdi(); k = 0; bus_free = 1;   // poll until (read & mask) == data
          do begin apb_xfer(0, a[15:0], 0, 4'h0, 3'd0); k++; if ((apb_rdata & m) != (d & m)) repeat (20) @(posedge clk_bus); end
          while ((apb_rdata & m) != (d & m) && k < t);
          bus_free = 0; wait (!busy_sof);
          chk((apb_rdata & m) == (d & m), $sformatf("line %0d: poll %04x = %08x expected %08x mask %08x after %0d reads", line_no, a, apb_rdata, d, m, k)); end
        "I": begin n = rdi(); bus_free = 1; repeat (n) @(posedge clk_phy); bus_free = 0; wait (!busy_sof); end
        "IB": begin n = rdi(); bus_free = 1; repeat (n) @(posedge clk_bus); bus_free = 0; wait (!busy_sof); end
        "RP": begin a = rdi(); apb_xfer(0, a[15:0], 0, 4'h0, 3'd0); $display("READ @%0t: %04x = %08x", $time, a, apb_rdata); end
        "PP": begin $display("PINS @%0t: mode=%02h (dmpd dppd susp_n term xcvr[1:0] op[1:0]) txvalid=%b linestate=%b int=%b", $time, {dmpd, dppd, suspend_n, termsel, xcvrsel, opmode}, utmi_txvalid, utmi_linestate, int_usb); end
        "ID": begin n = rdi(); repeat (n) @(posedge clk_phy); end      // delay inside a transaction: no keep-alive SOF
        "SG": begin d = rdi(); sof_period = rdi(); sofgen = d[0]; idle_cnt = 0; end
        "TK": begin pid = rdi(); a = rdi(); d = rdi(); m = rdi();                    // token: pid addr ep crc_flip
          f = 19'({d[3:0], a[6:0]}); b = new[3]; b[0] = pidb(pid[3:0]); b[1] = f[7:0];
          b[2] = {crc5_field(f, 11) ^ 5'(m), f[10:8]}; phy_send(b, 3, -1); end
        "DT": begin pid = rdi(); m = rdi(); n = rdi();                                // data: pid crc_flip len bytes
          p = new[n]; for (int i = 0; i < n; i++) p[i] = 8'(rdi());
          c16 = ~crc16_rem(p, n) ^ 16'(m); b = new[n + 3]; b[0] = pidb(pid[3:0]);
          for (int i = 0; i < n; i++) b[1 + i] = p[i];
          for (int i = 0; i < 8; i++) begin b[n + 1][i] = c16[15 - i]; b[n + 2][i] = c16[7 - i]; end
          phy_send(b, n + 3, -1); end
        "HS": begin pid = rdi(); b = new[1]; b[0] = pidb(pid[3:0]); phy_send(b, 1, -1); end
        "RXH": begin d = rdi(); n = rdi(); b = new[n]; for (int i = 0; i < n; i++) b[i] = 8'(rdi());   // n bytes, then RXActive held d cycles without data (stuck PHY)
          wait (!busy_sof); @(posedge clk_phy); utmi_rxactive <= 1;
          for (int i = 0; i < n; i++) begin utmi_datain <= {8'h00, b[i]}; utmi_rxvalid <= 1; @(posedge clk_phy); end
          utmi_rxvalid <= 0; repeat (d) @(posedge clk_phy); utmi_rxactive <= 0; t_rx_end = $realtime; repeat (ipg) @(posedge clk_phy); end
        "RAW": begin m = rdi(); n = rdi(); b = new[n]; for (int i = 0; i < n; i++) b[i] = 8'(rdi()); phy_send(b, n, m - 1); end
        "STRAY": begin n = rdi(); b = new[n]; for (int i = 0; i < n; i++) b[i] = 8'(rdi());   // n bytes with RXValid and no RXActive (non-compliant PHY, HDS 6.3, BUG-065)
          wait (!busy_sof); idle_cnt = 0;
          for (int i = 0; i < n; i++) begin @(posedge clk_phy); utmi_datain <= {8'h00, b[i]}; utmi_rxvalid <= 1; end
          @(posedge clk_phy); utmi_rxvalid <= 0; end
        "XH": begin pid = rdi(); t = rdi(); get_pkt(t, got, p);                        // expect handshake
          chk(got && p.size() == 1 && p[0] == pidb(pid[3:0]), $sformatf("line %0d: expected handshake PID %h, got %s", line_no, pid[3:0],
              got ? $sformatf("%0d byte(s), first %02x", p.size(), p[0]) : "nothing")); end
        "XD": begin pid = rdi(); t = rdi(); n = rdi(); b = new[n]; for (int i = 0; i < n; i++) b[i] = 8'(rdi());   // expect data packet
          get_pkt(t, got, p);
          chk(got && p.size() == n + 3 && p[0] == pidb(pid[3:0]), $sformatf("line %0d: expected data PID %h with %0d bytes, got %s", line_no, pid[3:0], n,
              got ? $sformatf("%0d byte(s), first %02x", p.size(), p[0]) : "nothing"));
          if (got && p.size() == n + 3) begin
            byte unsigned pl[]; k = 0; pl = new[n];
            for (int i = 0; i < n; i++) begin pl[i] = p[1 + i]; if (p[1 + i] != b[i]) k++; end
            chk(k == 0, $sformatf("line %0d: %0d payload byte(s) differ, got %02x %02x %02x %02x expected %02x %02x %02x %02x", line_no, k, n > 0 ? p[1] : 8'h0, n > 1 ? p[2] : 8'h0, n > 2 ? p[3] : 8'h0, n > 3 ? p[4] : 8'h0, n > 0 ? b[0] : 8'h0, n > 1 ? b[1] : 8'h0, n > 2 ? b[2] : 8'h0, n > 3 ? b[3] : 8'h0));
            c16 = ~crc16_rem(pl, n); k = 0;
            for (int i = 0; i < 8; i++) if (p[n + 1][i] != c16[15 - i] || p[n + 2][i] != c16[7 - i]) k++;
            chk(k == 0, $sformatf("line %0d: CRC16 of the DUT packet wrong", line_no));
          end end
        "XDB": begin pid = rdi(); t = rdi(); n = rdi(); d = rdi(); b = new[n]; for (int i = 0; i < n; i++) b[i] = 8'(rdi());   // expect a data packet with the inverted CRC16 and d wrong payload bytes (RAM parity error)
          get_pkt(t, got, p);
          chk(got && p.size() == n + 3 && p[0] == pidb(pid[3:0]), $sformatf("line %0d: expected data PID %h with %0d bytes, got %s", line_no, pid[3:0], n,
              got ? $sformatf("%0d byte(s), first %02x", p.size(), p[0]) : "nothing"));
          if (got && p.size() == n + 3) begin
            byte unsigned pl[]; k = 0; pl = new[n];
            for (int i = 0; i < n; i++) begin pl[i] = p[1 + i]; if (p[1 + i] != b[i]) k++; end
            chk(k == d, $sformatf("line %0d: %0d payload byte(s) differ, expected %0d (injected fault)", line_no, k, d));
            c16 = crc16_rem(pl, n); k = 0;
            for (int i = 0; i < 8; i++) if (p[n + 1][i] != c16[15 - i] || p[n + 2][i] != c16[7 - i]) k++;
            chk(k == 0, $sformatf("line %0d: the CRC16 of the DUT packet is not the inverted CRC16", line_no));
          end end
        "XT": begin pid = rdi(); a = rdi(); d = rdi(); t = rdi(); get_pkt(t, got, p);  // expect token: pid addr ep
          f = 19'({d[3:0], a[6:0]});
          chk(got && p.size() == 3 && p[0] == pidb(pid[3:0]) && p[1] == f[7:0] && p[2] == {crc5_field(f, 11), f[10:8]},
              $sformatf("line %0d: expected token PID %h addr %0d ep %0d, got %s", line_no, pid[3:0], a, d,
              got ? $sformatf("%0d byte(s): %02x %02x %02x", p.size(), p[0], p.size() > 1 ? p[1] : 8'h0, p.size() > 2 ? p[2] : 8'h0) : "nothing")); end
        "QD": begin a = rdi(); d = rdi(); pid = rdi(); n = rdi();                      // queue an expected OUT packet: channel ep pid len bytes
          k = xq_wr[a[3:0]]; if (a > 15 || k > 7 || n > 1024) $fatal(1, "QD: channel, packet or length out of range");
          xq_ep[a[3:0]][k[2:0]] = d; xq_pid[a[3:0]][k[2:0]] = pid; xq_len[a[3:0]][k[2:0]] = n; xq_wr[a[3:0]]++;
          for (int i = 0; i < n; i++) xq_dat[a[3:0]][k[2:0]][i[9:0]] = 8'(rdi()); end
        "XQ": begin byte unsigned pl[]; a = rdi(); t = rdi(); get_pkt(t, got, p);      // expect OUT token and data = first waiting packet of any channel: addr tmo
          d = (got && p.size() == 3) ? int'({p[2][2:0], p[1][7]}) : 0; f = 19'({d[3:0], a[6:0]});
          chk(got && p.size() == 3 && p[0] == pidb(4'h1) && p[1] == f[7:0] && p[2] == {crc5_field(f, 11), f[10:8]},
              $sformatf("line %0d: expected an OUT token to addr %0d, got %s", line_no, a,
              got ? $sformatf("%0d byte(s), first %02x", p.size(), p[0]) : "nothing"));
          get_pkt(t, got, p); m = -1;
          for (int q = 0; q < 16; q++) if (got && m < 0 && xq_rd[q] < xq_wr[q]) begin
            k = xq_rd[q]; n = xq_len[q][k[2:0]];
            if (xq_ep[q][k[2:0]] == d && p.size() == n + 3 && p[0] == pidb(4'(xq_pid[q][k[2:0]]))) begin
              m = q; for (int i = 0; i < n; i++) if (p[1 + i] != xq_dat[q][k[2:0]][i[9:0]]) m = -1;
            end
          end
          chk(m >= 0, $sformatf("line %0d: OUT packet of ep %0d is not the next packet of any channel, got %s", line_no, d,
              got ? $sformatf("%0d byte(s), first %02x %02x %02x", p.size(), p[0], p.size() > 1 ? p[1] : 8'h0, p.size() > 2 ? p[2] : 8'h0) : "nothing"));
          if (m >= 0) begin
            n = p.size() - 3; pl = new[n]; for (int i = 0; i < n; i++) pl[i] = p[1 + i];
            c16 = ~crc16_rem(pl, n); k = 0;
            for (int i = 0; i < 8; i++) if (p[n + 1][i] != c16[15 - i] || p[n + 2][i] != c16[7 - i]) k++;
            chk(k == 0, $sformatf("line %0d: CRC16 of the DUT packet wrong", line_no));
            $display("XQ @%0t: channel %0d packet %0d", $time, m, xq_rd[m]); xq_rd[m]++;
          end end
        "QE": begin k = 0; for (int q = 0; q < 16; q++) k += xq_wr[q] - xq_rd[q];        // every queued packet was received
          chk(k == 0, $sformatf("line %0d: %0d expected packet(s) not received", line_no, k)); end
        "XC": begin a = rdi(); d = rdi(); m = rdi(); t = rdi(); get_pkt(t, got, p); k = 0;   // expect a chirp or resume stream: min max value tmo
          if (got) for (int i = 0; i < p.size(); i++) if (p[i] != 8'(m)) k++;
          chk(got && k == 0 && p.size() >= a && p.size() <= d, $sformatf("line %0d: expected a stream of %02x with %0d..%0d bytes, got %s", line_no, m, a, d,
              got ? $sformatf("%0d byte(s), %0d different", p.size(), k) : "nothing")); end
        "XK": begin a = rdi(); d = rdi(); m = rdi(); t = rdi(); get_pkt(t, got, p); k = 0; n = 0;   // expect alternating chirps: min max min_transitions tmo
          if (got) begin
            for (int i = 0; i < p.size(); i++) if (p[i] != 8'h00 && p[i] != 8'hFF) k++;
            for (int i = 1; i < p.size(); i++) if (p[i] != p[i-1]) n++;
          end
          chk(got && k == 0 && p.size() >= a && p.size() <= d && n >= m, $sformatf("line %0d: expected alternating K/J chirp, %0d..%0d bytes, >= %0d transitions; got %s", line_no, a, d, m,
              got ? $sformatf("%0d byte(s), %0d odd, %0d transitions", p.size(), k, n) : "nothing")); end
        "XS": begin a = rdi(); d = rdi(); m = rdi(); t = rdi(); k = rdi(); n = rdi(); pid = rdi(); get_pkt(pid, got, p);   // expect a SPLIT token: hub sc port s e et tmo
          f = 19'(a[6:0]) | (19'(d[0]) << 7) | (19'(m[6:0]) << 8) | (19'(t[0]) << 15) | (19'(k[0]) << 16) | (19'(n[1:0]) << 17);
          chk(got && p.size() == 4 && p[0] == pidb(4'h8) && p[1] == f[7:0] && p[2] == f[15:8] && p[3] == {crc5_field(f, 19), f[18:16]},
              $sformatf("line %0d: expected SPLIT token hub %0d sc %0d port %0d s %0d e %0d et %0d, got %s", line_no, a, d[0], m, t[0], k[0], n[1:0],
              got ? $sformatf("%0d byte(s): %02x %02x %02x %02x", p.size(), p[0], p.size() > 1 ? p[1] : 8'h0, p.size() > 2 ? p[2] : 8'h0, p.size() > 3 ? p[3] : 8'h0) : "nothing")); end
        "XN": begin t = rdi(); get_pkt(t, got, p); chk(!got, $sformatf("line %0d: expected no packet, got %0d byte(s) first %02x", line_no, got ? p.size() : 0, got ? p[0] : 8'h0)); end
        "GAPB": begin a = rdi(); d = rdi(); chk(last_gap >= 100000 && last_gap - 100000 >= a && last_gap - 100000 <= d, $sformatf("line %0d: gap to the previous own packet %0d cycles outside [%0d, %0d]", line_no, last_gap - 100000, a, d)); end
        "GAP": begin a = rdi(); d = rdi(); chk(last_gap >= a && last_gap <= d, $sformatf("line %0d: response gap %0d cycles outside [%0d, %0d]", line_no, last_gap, a, d)); end
        "MW": begin a = rdi(); n = rdi(); for (int i = 0; i < n; i++) mem[a + i] = 8'(rdi()); end
        "MC": begin a = rdi(); n = rdi(); k = 0; for (int i = 0; i < n; i++) begin d = rdi(); if (mem[a + i] != 8'(d)) begin k++; if (k == 1) m = i; end end
          chk(k == 0, $sformatf("line %0d: memory at %05x: %0d byte(s) differ, first at offset %0d", line_no, a, k, m)); end
        "LS": begin d = rdi(); ls_auto = 0; utmi_linestate <= d[1:0]; end
        "LSR": begin a = rdi(); d = rdi();                                                 // line state that the PHY row gives with the attached
          k = (xcvrsel == 2'b00 && !termsel && opmode != 2'b01 && dppd && dmpd) ? 0 : ((d == 2) ? 2 : 1);   // device (d: 1 pull-up on D+, 2 on D-):
          chk(k == a, $sformatf("line %0d: the PHY row xcvr %b term %b opmode %b gives line state %0d, expected %0d", line_no, xcvrsel, termsel, opmode, k, a));
          utmi_linestate <= k[1:0]; ls_dev = d; ls_auto = 1; end                        // SE0 only under the high-speed terminations;
                                                                                       // from now on the line follows the row (until LS)
        "PIN": begin a = rdi(); d = rdi();
          case (a) 0: vbusvalid <= d[0]; 1: iddig <= d[0]; 2: hostdisc <= d[0]; 3: ovrcur_n <= d[0]; 4: slverr_en <= d[0]; 5: protect_en <= d[0];
            6: sessend <= d[0]; 7: avalid <= d[0]; 8: bvalid_pin <= d[0]; default: ; endcase end
        "XP": begin a = rdi(); d = rdi(); m = rdi();                                   // expect output pins: group value mask
          case (a)
            0: k = {dmpd, dppd, suspend_n, termsel, xcvrsel, opmode};
            1: k = {int_usb};
            2: k = {drvvbus, vbus_pwr_en};
            3: k = {utmi_txvalid};
            default: k = 0;
          endcase
          chk((k & m) == (d & m), $sformatf("line %0d: pin group %0d = %0h expected %0h mask %0h", line_no, a, k, d, m)); end
        "WP": begin a = rdi(); d = rdi(); m = rdi(); t = rdi(); k = 0;                  // wait for pins: group value mask timeout(phy cycles)
          n = 0;
          while (n < t) begin
            case (a) 0: k = {dmpd, dppd, suspend_n, termsel, xcvrsel, opmode}; 1: k = {int_usb}; 2: k = {drvvbus, vbus_pwr_en}; 3: k = {utmi_txvalid}; default: k = 0; endcase
            if ((k & m) == (d & m)) break;
            @(posedge clk_phy); n++;
          end
          chk((k & m) == (d & m), $sformatf("line %0d: pin group %0d did not reach %0h (mask %0h) in %0d cycles, last %0h", line_no, a, d, m, t, k)); last_gap = n; end
        "BP": begin bp_pct = rdi(); end
        "AXH": begin a = rdi(); d = rdi(); if (a == 0) aw_hold = d; else ar_hold = d; end     // hold AWREADY (0) or ARREADY (1) low for d CLK-BUS cycles
        "FSP": begin d = rdi(); fsp_turn = rdi(); fsp_bt = ((d == 2) ? 40.0 : 5.0) * 8.0 / UTMI_W; ls_auto = 0; fsp = d;     // serial PHY model: 0 off, 1 full, 2 low speed; turn-around of the partner in bit times
          fsp_last = fsp_j(); if (d != 0) utmi_linestate <= fsp_j(); end
        "FSC": begin a = rdi(); d = rdi(); m = rdi();                                  // at least a packets of the DUT, gap at least d and response at most m (1/100 bit time)
          chk(fsp_n >= a && fsp_min * 100.0 >= real'(d) && fsp_max * 100.0 <= real'(m),
              $sformatf("line %0d: %0d packets, smallest gap %0.2f bit times, slowest response %0.2f bit times", line_no, fsp_n, fsp_min, fsp_max)); end
        "TXR": begin txready_low = rdi(); end
        "AXE": begin a = rdi(); d = rdi(); m = rdi(); if (a == 0) err_wr_at = d; else err_rd_at = d; err_code = m; end
        "WIN": begin win_lo = rdi(); win_hi = rdi(); win_on = 1; end
        "PCLKA": begin d = rdi(); pclk_auto = d[0]; end
        "PCLK": begin d = rdi(); pclk_on = d[0]; end
        "PCLKD": begin d = rdi(); pclk_dly = real'(d); end                                // PHY clock restart delay in ns (DEC-049)
        "XWAKE": begin a = rdi(); d = rdi(); chk(act_wake == a && act_spur >= d, $sformatf("line %0d: utmilp wakes %0d spurious %0d, expected exactly %0d wakes and at least %0d spurious", line_no, act_wake, act_spur, a, d)); end   // UTMILP-LINE SVA-017 activity: exact wake count
        "CLK": begin d = rdi(); t_bus = real'(d) / 100.0; end
        "RST": begin d = rdi(); rst_n = 0; repeat (d) @(posedge clk_bus); rst_n = 1; repeat (20) @(posedge clk_bus); end
        "IPG": begin ipg = rdi(); end
        "SOF": begin a = rdi(); d = rdi(); m = rdi();                                    // SOF packets since the previous SOF operation >= a, interval in [d, m] ns
          // 2026-11-24 oracle audit: the count was cumulative from the start of the run, so "at least one SOF after the resume"
          // was always true; the interval window was not checked with fewer than two SOF packets.
          chk(sof_cnt - sof_base >= a, $sformatf("line %0d: %0d SOF packets since the previous SOF check, expected at least %0d", line_no, sof_cnt - sof_base, a));
          if (sof_cnt - sof_base >= 2) chk(sof_min >= real'(d) && sof_max <= real'(m), $sformatf("line %0d: SOF interval %0.1f..%0.1f ns outside [%0d, %0d]", line_no, sof_min, sof_max, d, m));
          sof_base = sof_cnt; sof_min = 1e12; sof_max = 0; sof_t_last = 0; end
        "SOFW": begin a = rdi();                                                           // frame number sequence ok and at least a roll-overs since the last SOFW (a = 0: restart)
          if (a > 0) begin
            chk(sof_seq_err == 0, $sformatf("line %0d: %0d SOF frame number jumps", line_no, sof_seq_err));
            chk(sof_wrap >= a, $sformatf("line %0d: %0d frame number roll-overs, expected at least %0d", line_no, sof_wrap, a));
          end
          sof_seq_err = 0; sof_wrap = 0; sof_fn = -1; end
        "NSOF": begin d = rdi(); a = sof_cnt; sof_mark = sof_cnt; repeat (d) @(posedge clk_phy);                // no SOF packet for d CLK-PHY cycles
          chk(sof_cnt == a, $sformatf("line %0d: %0d SOF packets in a window without SOF", line_no, sof_cnt - a)); end
        "SOFR": begin a = rdi();                                                           // at least a SOF packets since the last NSOF
          chk(sof_cnt - sof_mark >= a, $sformatf("line %0d: %0d SOF packets since the window, expected at least %0d", line_no, sof_cnt - sof_mark, a)); end
        "WSOF": begin d = rdi(); a = sof_cnt + d; k = q_pkt.size();                     // wait for d more SOF packets; no other packet may appear meanwhile
          while (sof_cnt < a) @(posedge clk_phy);
          chk(q_pkt.size() == k, $sformatf("line %0d: %0d unexpected packet(s) while waiting for %0d SOF packets", line_no, q_pkt.size() - k, d)); end
        "SOFT": begin sof_tref = sof_t_last; sof_tfirst = 0; sof_want = 1; end                // reference: the last SOF so far; record the next one
        "SOFQ": begin d = rdi(); m = rdi(); begin real dt, e; int k; dt = sof_tfirst - sof_tref; k = $rtoi(dt / d + 0.5); e = dt - k * d;
          chk(sof_tfirst > 0 && e <= m && e >= -m, $sformatf("line %0d: first SOF after the reference is %0.1f ns later: %0d periods %0.1f ns off (limit %0d)", line_no, dt, k, e, m)); end end
        "TM": begin t_mark = $realtime; end                                               // mark the time
        "TC": begin a = rdi(); d = rdi(); n = int'(($realtime - t_mark) / T_PHY);           // CLK-PHY cycles since the mark in [a, d]
          chk(n >= a && n <= d, $sformatf("line %0d: %0d CLK-PHY cycles since the time mark, expected %0d to %0d", line_no, n, a, d)); end
        "SOFM": begin sof_mk2 = sof_cnt; end                                               // mark the SOF count
        "SOFD": begin a = rdi(); d = rdi();                                                 // SOF packets since the mark are in [a, d]
          chk(sof_cnt - sof_mk2 >= a && sof_cnt - sof_mk2 <= d, $sformatf("line %0d: %0d SOF packets since the mark, expected %0d to %0d", line_no, sof_cnt - sof_mk2, a, d)); end
        "KSOF": begin d = rdi(); keep_sof = d[0]; end
        "FLUSH": begin repeat (4) @(posedge clk_phy); q_pkt.delete(); q_t0.delete(); q_gap.delete(); end
        "WD": begin d = rdi(); wd_limit = longint'(d) * 64'd1000000; end
        "B": begin void'($fscanf(fd, "%s", s)); $fdisplay(fd_bin, "%s %0d", s, errors); end
        "CHK": begin void'($fscanf(fd, "%s", s)); cp_close(); cp_id = s; cp_base = checks; cp_n++; $display("CHKPT @%0t: %s", $time, s); end
        "MSG": begin void'($fgets(s, fd)); $display("MSG @%0t:%s", $time, s.substr(0, s.len() - 2)); end
        "END": begin finish_run(); end
        default: begin errors++; $display("FAIL: unknown operation '%s' at item %0d", op, line_no); finish_run(); end
      endcase
    end
    finish_run();
  end
endmodule
