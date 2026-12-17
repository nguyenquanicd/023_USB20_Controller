// T6 (PB-49, PB-50): AXI-slave read window of m_usb2_axs, 32-bit rows.
// The FIFO manager is modelled: every OP_RD returns the next row of a running read offset
// (as m_usb2_fifo does), OP_POP is counted. Scenario A: a 128-byte packet (32 rows) read with
// two 16-beat bursts; it must be popped after the second burst. Scenario B: a 12-byte packet
// (3 rows) read with one 16-beat burst; the burst must end with RLAST.
`timescale 1ns/1ps
module tb_t6_axs_read;
  localparam int NCH = 2, NEP1 = 2;
  logic clk = 0, rst_n = 0;
  always #5 clk = ~clk;

  logic rq_vld; logic [2:0] rq_op; logic [4:0] rq_q; logic [31:0] rq_data;
  logic rs_vld; logic [31:0] rs_data; logic rs_pop;
  logic ev_vld = 0; logic [1:0] ev_type = 0; logic [4:0] ev_q = 0; logic [16:0] ev_val = 0; logic ev_pop;
  logic arvalid = 0, arready; logic [31:0] araddr = 0; logic [7:0] arlen = 0;
  logic rvalid, rlast; logic [31:0] rdata; logic [1:0] rresp;
  logic [NCH-1:0][31:0] dmach_map;
  logic [NEP1-1:0][31:0] z_ep = '0;

  assign dmach_map[0] = (32'd1 << 6) | 32'd2;   // channel 0: enabled, read direction, queue 2
  assign dmach_map[1] = '0;

  m_usb2_axs #(.PARA_USB2_AXI_DATA_W(32), .PARA_USB2_NUM_DMA_CH(NCH), .PARA_USB2_NEP1(NEP1),
               .PARA_USB2_FIFO_DEPTH(1024), .PARA_USB2_NHC(1)) dut (
    .i_clk_bus(clk), .i_rst_n_bus(rst_n), .i_core_en(1'b1), .i_soft_busy(1'b0), .i_soft_act(1'b0), .o_quiet(),
    .i_win_en(1'b1), .i_req_thr(8'd0), .i_fifo_hnp(32'd0), .i_fifo_hpt(32'd0),
    .i_epi_ctrl(z_ep), .i_epi_fifo(z_ep), .i_dmach_map(dmach_map), .i_fl_tx(1'b0), .i_tx_sel(5'd0),
    .o_err_evt(), .o_dma_req(), .i_dma_ack('0),
    .o_rq_vld(rq_vld), .o_rq_op(rq_op), .o_rq_q(rq_q), .o_rq_data(rq_data), .i_rq_rdy(1'b1),
    .i_rs_vld(rs_vld), .i_rs_data(rs_data), .o_rs_pop(rs_pop),
    .i_ev_vld(ev_vld), .i_ev_type(ev_type), .i_ev_q(ev_q), .i_ev_val(ev_val), .o_ev_pop(ev_pop),
    .i_axis_awid('0), .i_axis_awaddr('0), .i_axis_awlen('0), .i_axis_awsize('0), .i_axis_awburst('0),
    .i_axis_awvalid(1'b0), .o_axis_awready(), .i_axis_wdata('0), .i_axis_wstrb('0), .i_axis_wlast(1'b0),
    .i_axis_wvalid(1'b0), .o_axis_wready(), .o_axis_bid(), .o_axis_bresp(), .o_axis_bvalid(), .i_axis_bready(1'b1),
    .i_axis_arid('0), .i_axis_araddr(araddr), .i_axis_arlen(arlen), .i_axis_arsize(3'd2), .i_axis_arburst(2'd1),
    .i_axis_arvalid(arvalid), .o_axis_arready(arready),
    .o_axis_rid(), .o_axis_rdata(rdata), .o_axis_rresp(rresp), .o_axis_rlast(rlast), .o_axis_rvalid(rvalid),
    .i_axis_rready(1'b1));

  // FIFO manager model: response FIFO of rows, read offset, pop counter.
  int rd_off = 0, pops = 0; int rsq[$];
  assign rs_vld  = (rsq.size() != 0);
  assign rs_data = rs_vld ? rsq[0] : 32'hX;
  always @(posedge clk) begin
    if (rs_pop && rsq.size() != 0) void'(rsq.pop_front());
    if (rq_vld && rq_op == 3'd2) begin rsq.push_back(rd_off); rd_off++; end
    if (rq_vld && rq_op == 3'd3) begin pops++; $display("T6   OP_POP at %0t (rows read %0d)", $time, rd_off); end
  end

  task automatic packet(input int bytes);
    @(posedge clk); ev_vld <= 1; ev_type <= 2'd0; ev_q <= 5'd2; ev_val <= 17'(bytes);
    @(posedge clk); ev_vld <= 0;
    repeat (3) @(posedge clk);
  endtask

  task automatic burst(input int len, output int beats, output bit got_last, output bit hung);
    int cyc = 0;
    beats = 0; got_last = 0; hung = 0;
    @(posedge clk); araddr <= 32'h0000_0000; arlen <= 8'(len - 1); arvalid <= 1;
    do @(posedge clk); while (!arready);
    arvalid <= 0;
    while (!got_last && cyc < 2000) begin
      @(posedge clk); cyc++;
      if (rvalid) begin beats++; if (rlast) got_last = 1; end
    end
    hung = !got_last;
    repeat (5) @(posedge clk);
  endtask

  initial begin
    int b; bit l, h; int pops_a;
    repeat (5) @(posedge clk); rst_n = 1; repeat (5) @(posedge clk);
    // Scenario A
    packet(128);
    burst(16, b, l, h); $display("T6 A burst 1: %0d beats, rlast %0d, hung %0d, pops %0d", b, l, h, pops);
    burst(16, b, l, h); $display("T6 A burst 2: %0d beats, rlast %0d, hung %0d, pops %0d", b, l, h, pops);
    repeat (20) @(posedge clk);
    pops_a = pops;
    burst(16, b, l, h); $display("T6 A burst 3 (should find no packet): %0d beats, rresp %0d, rows read so far %0d", b, rresp, rd_off);
    $display("T6 RESULT A: 128-byte packet read in two 16-beat bursts -> %s",
             (pops_a == 0) ? "never popped, third burst reads past it (PB-49 CONFIRMED)" : "popped (PB-49 NOT CONFIRMED)");
    // Scenario B on a fresh reset
    rst_n = 0; rsq.delete(); rd_off = 0; pops = 0; repeat (3) @(posedge clk); rst_n = 1; repeat (5) @(posedge clk);
    packet(12);
    burst(16, b, l, h); $display("T6 B burst: %0d beats, rlast %0d, hung %0d, arready %0d", b, l, h, arready);
    $display("T6 RESULT B: 3-row packet, 16-beat burst -> %s",
             h ? "no RLAST, read channel hangs (PB-50 CONFIRMED)" : "burst completed (PB-50 NOT CONFIRMED)");
    $finish;
  end
  initial begin #2ms; $display("T6 TIMEOUT"); $finish; end
endmodule
