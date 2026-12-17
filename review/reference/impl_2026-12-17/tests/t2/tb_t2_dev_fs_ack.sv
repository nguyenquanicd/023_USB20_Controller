// T2 (PB-02): full-speed device IN, host ACK returned D CLK-PHY cycles after i_tx_done.
// Sweeps D; reports for each D whether the engine commits (ACK taken) or cancels (time-out).
// Realistic full-speed minimum for D at 60 MHz (5 CLK per bit) is about 145 cycles:
// last data byte still on the wire (8 bit) + EOP (3 bit) + host turnaround (>= 2 bit)
// + ACK SYNC and PID (16 bit) before the PHY presents the PID byte, plus PHY pipeline delays.
`timescale 1ns/1ps
module tb_t2_dev_fs_ack;
  localparam int NEP1 = 2;
  logic clk = 0, rst_n = 0;
  always #8.333 clk = ~clk;

  logic tok_vld = 0; logic [3:0] tok_pid = 0; logic [10:0] tok_fld = 0;
  logic hs_vld = 0;  logic [3:0] hs_pid = 0;
  logic tx_done = 0;
  logic [NEP1-1:0][31:0] epi_ctrl = '0, epi_xfer = '0, zero32 = '0;
  logic [NEP1*17-1:0] ep_cnt;
  logic tx_req, txr_commit, txr_cancel;
  logic [NEP1-1:0][31:0] epi_int_set;

  m_usb2_dev #(.PARA_USB2_NEP1(NEP1), .PARA_USB2_UTMI_W(8)) dut (
    .i_clk_phy(clk), .i_rst_n_core(rst_n), .i_dev_act(1'b1), .i_speed_hs(1'b0), .i_test_nak(1'b0),
    .i_tok_vld(tok_vld), .i_tok_ext(1'b0), .i_tok_efld(11'd0), .i_tok_pid(tok_pid), .i_tok_fld(tok_fld),
    .i_hs_vld(hs_vld), .i_hs_pid(hs_pid), .i_dat_sop(1'b0), .i_dat_pid(4'd0), .i_dat_n(2'd0), .i_dat_b(16'd0),
    .i_dat_end(1'b0), .i_dat_ok(1'b0), .i_dat_len(12'd0),
    .o_tx_req(tx_req), .o_tx_kind(), .o_tx_pid(), .o_tx_len(), .i_tx_done(tx_done), .i_tx_fail(1'b0),
    .o_rxw_sop(), .o_rxw_tag(), .o_rxw_n(), .o_rxw_b(), .o_rxw_end(), .o_rxw_ok(), .o_rxw_len(),
    .i_rx_free(17'd256), .i_plq_free(1'b1), .o_txr_start(), .o_txr_q(), .o_txr_len(),
    .o_txr_commit(txr_commit), .o_txr_cancel(txr_cancel), .i_ep_cnt(ep_cnt),
    .i_dctrl(32'd5), .i_lpm_cfg(32'd0), .i_epi_ctrl(epi_ctrl), .i_epi_xfer(epi_xfer), .i_epi_int_en(zero32),
    .i_epo_ctrl(zero32), .i_epo_xfer(zero32), .i_epo_int_en(zero32),
    .o_epi_ctrl_pub(), .o_epi_xfer_pub(), .o_epo_ctrl_pub(), .o_epo_xfer_pub(),
    .o_epi_int_set(epi_int_set), .o_epo_int_set(), .o_epi_ctrl_clr(), .o_epo_ctrl_clr(),
    .o_frame(), .o_uframe(), .o_evt_sof(), .o_evt_xfer(), .i_tx_starve(1'b0), .o_evt_udf(),
    .o_lpm_vld(), .o_lpm_hird(), .o_lpm_rw());

  assign ep_cnt = {17'd16, 17'd0};           // endpoint 1 holds 16 rows (64 bytes)

  int commits, cancels, max_ok;
  task automatic one_in(input int d, output bit ok);
    bit got_commit, got_cancel;
    // arm IN endpoint 1: bulk, mps 64, xsize 64, pkt_cnt 1, then the ep_en edge (bit 22)
    epi_xfer[1] = (32'd1 << 19) | 32'd64;
    epi_ctrl[1] = (32'd2 << 11) | 32'd64;
    @(posedge clk); epi_ctrl[1][22] = 1'b1; repeat (3) @(posedge clk); epi_ctrl[1][22] = 1'b0;
    repeat (4) @(posedge clk);
    // IN token for address 5, endpoint 1
    tok_pid = 4'h9; tok_fld = {4'd1, 7'd5}; tok_vld = 1; @(posedge clk); tok_vld = 0;
    wait (tx_req); repeat (3) @(posedge clk);
    tx_done = 1; @(posedge clk); tx_done = 0;
    got_commit = 0; got_cancel = 0;
    fork
      begin repeat (d - 1) @(posedge clk); hs_pid = 4'h2; hs_vld = 1; @(posedge clk); hs_vld = 0; end
      begin repeat (d + 20) begin @(posedge clk); if (txr_commit) got_commit = 1; if (txr_cancel) got_cancel = 1; end end
    join
    ok = got_commit & ~got_cancel;
    $display("T2 D=%0d commit=%0d cancel=%0d -> %s", d, got_commit, got_cancel, ok ? "ACK taken" : "TIME-OUT");
    repeat (20) @(posedge clk);
  endtask

  initial begin
    bit ok;
    repeat (5) @(posedge clk); rst_n = 1; repeat (5) @(posedge clk);
    max_ok = -1;
    for (int k = 0; k < 11; k++) begin
      int d;
      d = (k == 0) ? 40 : (k == 1) ? 60 : (k == 2) ? 80 : (k == 3) ? 84 : (k == 4) ? 85 : (k == 5) ? 86 :
          (k == 6) ? 90 : (k == 7) ? 100 : (k == 8) ? 120 : (k == 9) ? 145 : 180;
      one_in(d, ok);
      if (ok) begin commits++; if (d > max_ok) max_ok = d; end else cancels++;
    end
    $display("T2 RESULT: largest ACK delay accepted = %0d CLK-PHY cycles; realistic FS minimum ~145 -> %s",
             max_ok, (max_ok < 145) ? "PB-02 CONFIRMED" : "PB-02 NOT CONFIRMED");
    $finish;
  end
  initial begin #20ms; $display("T2 TIMEOUT"); $finish; end
endmodule
