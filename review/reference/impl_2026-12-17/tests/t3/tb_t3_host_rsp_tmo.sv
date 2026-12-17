// T3 (PB-03): host IN response time-out per port speed.
// After the IN token (i_tx_done) the device data packet start (i_dat_sop) is reported D CLK-PHY
// cycles later; the host passes when it answers the good DATA0 with an ACK request.
// Bus facts at 60 MHz (8-bit UTMI): HS 8 bit/CLK, FS 5 CLK/bit, LS 40 CLK/bit.
// USB 2.0 7.1.19: HS host time-out 736..816 bit times (92..102 CLK); FS/LS 16..18 bit times.
// A LS device answering with zero turnaround still needs its 8-bit SYNC (320 CLK) before RxActive
// data, so the earliest LS i_dat_sop is about 400 CLK after the token EOP.
`timescale 1ns/1ps
module tb_t3_host_rsp_tmo;
  localparam int NHC = 2;
  logic clk = 0, rst_n = 0;
  always #8.333 clk = ~clk;

  logic [1:0] speed = 2'd0;
  logic dat_sop = 0, dat_end = 0;
  logic tx_req, tx_done = 0;
  logic [2:0] tx_kind; logic [3:0] tx_pid;
  logic [NHC-1:0][31:0] hc_ctrl = '0, hc_xfer = '0, zero32 = '0;

  m_usb2_host #(.PARA_USB2_NHC(NHC), .PARA_USB2_UTMI_W(8)) dut (
    .i_clk_phy(clk), .i_rst_n_core(rst_n), .i_host_act(1'b1), .i_host_quiet(1'b0), .i_port_speed(speed),
    .i_hs_vld(1'b0), .i_hs_pid(4'd0), .i_dat_sop(dat_sop), .i_dat_pid(4'h3), .i_dat_n(2'd1), .i_dat_b(16'h00AA),
    .i_dat_end(dat_end), .i_dat_ok(dat_end), .i_dat_len(12'd8),
    .o_tx_req(tx_req), .o_tx_kind(tx_kind), .o_tx_pid(tx_pid), .o_tx_fld(), .o_tx_len(),
    .i_tx_done(tx_done), .i_tx_fail(1'b0),
    .o_rxw_sop(), .o_rxw_tag(), .o_rxw_n(), .o_rxw_b(), .o_rxw_end(), .o_rxw_ok(), .o_rxw_len(),
    .i_rx_free(17'd256), .i_plq_free(1'b1), .o_txr_start(), .o_txr_q(), .o_txr_len(),
    .o_txr_commit(), .o_txr_cancel(), .i_q_cnt('0), .i_hq_own(8'd0), .o_hq_busy(),
    .i_hport(32'h10), .i_sof_cfg(32'd7500),
    .i_hc_ctrl(hc_ctrl), .i_hc_split(zero32), .i_hc_xfer(hc_xfer), .i_hc_int_en(zero32), .i_hc_cfg(zero32),
    .o_hc_xfer_pub(), .o_hc_cfg_pub(), .o_hc_int_set(), .o_hc_ctrl_clr(),
    .o_frame(), .o_evt_sof(), .o_evt_xfer(), .o_lpm_evt(), .o_lpm_ack(), .o_lpm_clr());

  // Transmit side: every request other than the IN token completes 3 cycles later.
  bit in_tok_done; bit ack_seen; int ntok;
  always @(posedge clk) begin
    if (tx_req && !tx_done) begin
      repeat (3) @(posedge clk);
      if (tx_kind == 3'd0 && tx_pid == 4'h2) ack_seen = 1;
      if (tx_kind == 3'd1 && tx_pid == 4'h9) begin in_tok_done = 1; ntok++; end
      tx_done <= 1; @(posedge clk); tx_done <= 0; @(posedge clk);
    end
  end

  task automatic one_in(input logic [1:0] spd, input int d, output bit ok);
    speed = spd;
    ack_seen = 0; in_tok_done = 0; ntok = 0;
    hc_xfer[0] = (32'd1 << 19) | 32'd8;                 // 8 bytes, 1 packet, DATA0
    hc_ctrl[0] = (32'd3 << 20) | (32'd1 << 15) | (32'd2 << 16) | (32'd1 << 11) | 32'd8; // addr 3, IN, bulk, ep1, mps 8
    @(posedge clk); hc_ctrl[0][31] = 1'b1; repeat (3) @(posedge clk); hc_ctrl[0][31] = 1'b0;
    wait (in_tok_done);
    repeat (d) @(posedge clk);
    begin int nt; nt = ntok; dat_sop = 1; @(posedge clk); dat_sop = 0; ntok_at_sop = nt; end
    repeat (12) @(posedge clk);
    dat_end = 1; @(posedge clk); dat_end = 0;
    repeat (40) @(posedge clk);
    ok = ack_seen && ntok_at_sop == 1;
    $display("T3 speed=%s D=%0d -> %s", (spd == 0) ? "HS" : (spd == 1) ? "FS" : "LS", d, ok ? "data accepted (ACK)" : $sformatf("TIME-OUT (%0d IN tokens before the data)", ntok_at_sop));
    hc_ctrl[0][30] = 1'b1; repeat (3) @(posedge clk); hc_ctrl[0][30] = 1'b0; repeat (200) @(posedge clk);
  endtask

  int ntok_at_sop;
  int dl[$] = '{60, 92, 102, 120, 150, 158, 160, 162, 170, 200, 400, 700};
  initial begin
    bit ok; int mx[3];
    repeat (5) @(posedge clk); rst_n = 1; repeat (5) @(posedge clk);
    for (int s = 0; s < 3; s++) begin
      mx[s] = -1;
      foreach (dl[k]) begin one_in(s[1:0], dl[k], ok); if (ok && dl[k] > mx[s]) mx[s] = dl[k]; end
    end
    $display("T3 RESULT: largest i_dat_sop delay accepted: HS %0d, FS %0d, LS %0d CLK-PHY", mx[0], mx[1], mx[2]);
    $display("T3 RESULT: HS limit 102 CLK (816 bit) -> %s; LS earliest real SOP ~400 CLK -> %s",
             (mx[0] > 102) ? "host waits too long (PB-03 HS part CONFIRMED)" : "HS within limit",
             (mx[2] < 400) ? "every LS answer times out (PB-03 LS part CONFIRMED)" : "LS ok");
    $finish;
  end
  initial begin #200ms; $display("T3 TIMEOUT"); $finish; end
endmodule
