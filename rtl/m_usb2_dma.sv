/*
 * Project      : USB 2.0 Controller
 * Author       : Nguyen Hung Quan (user)
 * AI Flow      : VLSIT RTL Generator AI Automation Flow
 * AI Flow Page : https://github.com/nguyenquanicd/VLSIT_RTL_Generator_AI_Model
 * Date         : 2026-11-20
 * Description  : AXI4 master DMA in CLK-BUS (section 10.5, FEAT-006, DEC-010). Receive drain:
 *                for each packet event of the FIFO manager (tag, length) it reads the rows of
 *                the head packet through the bus port, writes them to the memory buffer of the
 *                endpoint or channel (INCR bursts of at most burst_len beats, never across a 4
 *                KB boundary, last beat with write strobes), moves the buffer address forward by
 *                the padded size and releases the packet. Transmit fill: when an IN endpoint or
 *                a host OUT channel is armed, it reads the transfer packet by packet from
 *                memory, writes the rows into the transmit queue and commits each packet once
 *                the queue has the room (credit counters from the credit events). The fill
 *                moves one packet per grant and keeps one job per IN endpoint and per host OUT
 *                channel: EP0 first, then round robin over the jobs whose queue has room, so a
 *                full queue is passed over instead of waited for (DEC-050). A job ends at a
 *                packet boundary when its endpoint or channel is disabled, halted or its queue
 *                is flushed. A flush is ordered with the data: the engine sends it to the FIFO
 *                manager behind its rows and takes the credit back on the FLUSHED event. The
 *                two host class queues hold the data of one channel at a time (DEC-051).
 *                o_rx_idle and o_tx_idle report that the engine no longer uses a buffer
 *                (DEC-052). One AXI beat
 *                is one RAM row, so the AXI data width equals four chunks of the UTMI+ width
 *                (DEC-010). Buffer addresses must be aligned to the row size. Scatter-gather
 *                (build option PARA_USB2_SG_EN, DEC-013): the address field of the CSR points to
 *                a list of 8-byte descriptors, one per packet {buffer address, length, last and
 *                ioc bits, status}; the engine reads the descriptor, moves the packet, writes
 *                back done, err, short and the bytes not transferred and moves the pointer to
 *                the next descriptor.
 */
`timescale 1ns/1ps

module m_usb2_dma #(
  // Parameter Description: AXI data width, equal to the RAM row width.
  // Parameter values: 32 or 64; default is 32.
  // Parameter unit: bit
  parameter logic [31:0] PARA_USB2_AXI_DATA_W = 32,
  // Parameter Description: AXI address width.
  // Parameter values: 32, 40 or 64; default is 32.
  // Parameter unit: bit
  parameter logic [31:0] PARA_USB2_AXI_ADDR_W = 32,
  // Parameter Description: AXI ID width.
  // Parameter values: 1 to 8; default is 4.
  // Parameter unit: bit
  parameter logic [31:0] PARA_USB2_AXI_ID_W = 4,
  // Parameter Description: device endpoint entries per direction (EP0 and the others).
  // Parameter values: 2 to 16; default is 9.
  // Parameter unit: count
  parameter logic [31:0] PARA_USB2_NEP1 = 9,
  // Parameter Description: number of host channels.
  // Parameter values: 1 to 16; default is 8.
  // Parameter unit: count
  parameter logic [31:0] PARA_USB2_NHC = 8,
  // Parameter Description: 1 builds the scatter-gather descriptor engine (DEC-013).
  // Parameter values: 0 or 1; default is 0.
  // Parameter unit: none
  parameter logic [31:0] PARA_USB2_SG_EN = 0,
  // Parameter Description: RAM depth in 32-bit words; sets the width of the credit counters.
  // Parameter values: power of two from 256 to 32768; default is 1024.
  // Parameter unit: word
  parameter logic [31:0] PARA_USB2_FIFO_DEPTH = 1024,
  // Parameter Description: 0 shares two host class queues with an owner; 1 gives every host
  // channel its own queue (DEC-051).
  // Parameter values: 0 or 1; default is 0.
  // Parameter unit: none
  parameter logic [31:0] PARA_USB2_HOST_CHQ_EN = 0,
  // Parameter Description: size of one channel queue when PARA_USB2_HOST_CHQ_EN is 1.
  // Parameter values: 16 to 16384, even for a 64-bit row; default is 128.
  // Parameter unit: 32-bit word
  parameter logic [31:0] PARA_USB2_HOST_CHQ_WORDS = 128,
  localparam logic [31:0] LPARA_NQ        = PARA_USB2_NEP1 + 32'd1 +
                                            ((PARA_USB2_HOST_CHQ_EN != 32'd0) ? PARA_USB2_NHC : 32'd2),
  localparam logic [31:0] LPARA_NS        = PARA_USB2_NEP1 + PARA_USB2_NHC,
  localparam logic [31:0] LPARA_MISS_MAX  = 32'd2 * LPARA_NS + 32'd2,
  localparam logic [31:0] LPARA_HQ_NP     = PARA_USB2_NEP1 + 32'd1,
  localparam logic [31:0] LPARA_ROW_W     = PARA_USB2_AXI_DATA_W,
  localparam logic [31:0] LPARA_BYTES     = PARA_USB2_AXI_DATA_W / 32'd8,
  localparam logic [31:0] LPARA_BSH       = (PARA_USB2_AXI_DATA_W == 32'd64) ? 32'd3 : 32'd2,
  localparam logic [31:0] LPARA_SH        = (PARA_USB2_AXI_DATA_W == 32'd64) ? 32'd1 : 32'd0,
  localparam logic [31:0] LPARA_OP_WR     = 1,
  localparam logic [31:0] LPARA_OP_RD     = 2,
  localparam logic [31:0] LPARA_OP_POP    = 3,
  localparam logic [31:0] LPARA_OP_COMMIT = 4,
  localparam logic [31:0] LPARA_OP_FLUSH  = 5,
  localparam logic [31:0] LPARA_EV_PKT    = 0,
  localparam logic [31:0] LPARA_EV_CRD    = 1,
  localparam logic [31:0] LPARA_EV_FLD    = 2,
  localparam logic [31:0] LPARA_EVQ_N     = 8,
  localparam logic [31:0] LPARA_EVQ_W     = 3,
  localparam logic [31:0] LPARA_OUTST_MAX = 4,
  localparam logic [31:0] LPARA_ONE       = 1,
  localparam logic [31:0] LPARA_CW        = $clog2(PARA_USB2_FIFO_DEPTH >> ((PARA_USB2_AXI_DATA_W == 32'd64) ? 32'd1 : 32'd0)) + 32'd1,
  localparam logic [31:0] LPARA_DESC_OFF  = (PARA_USB2_AXI_DATA_W == 32'd64) ? 32'd0 : 32'd4,
  localparam logic [31:0] LPARA_DESC_ARL  = (PARA_USB2_AXI_DATA_W == 32'd64) ? 32'd0 : 32'd1,
  localparam logic [31:0] LPARA_BURST_MAX = 16,
  localparam logic [31:0] LPARA_DESC_SZ   = 8
) (
  // Clock and reset
  input  wire                               i_clk_bus,
  input  wire                               i_rst_n_bus,

  // Control from the CSR (bus domain)
  input  wire                               i_core_en,
  input  wire                               i_soft_busy,
  input  wire                               i_soft_act,
  output logic                              o_quiet,
  input  wire                               i_dma_en,
  input  wire                               i_role_host,
  input  wire                               i_fl_tx,
  input  wire                               i_sg_mode,
  input  wire                               i_win_en,
  input  wire                               i_err_stop,
  input  wire  [31:0]                       i_win_base,
  input  wire  [31:0]                       i_win_lim,
  input  wire  [4:0]                        i_tx_sel,
  input  wire  [31:0]                       i_dma_cfg,
  input  wire  [31:0]                       i_dma_hi,
  input  wire  [31:0]                       i_fifo_hnp,
  input  wire  [31:0]                       i_fifo_hpt,
  input  wire  [PARA_USB2_NEP1-1:0][31:0]   i_epi_ctrl,
  input  wire  [PARA_USB2_NEP1-1:0][31:0]   i_epi_xfer,
  input  wire  [PARA_USB2_NEP1-1:0][31:0]   i_epi_dma,
  input  wire  [PARA_USB2_NEP1-1:0][31:0]   i_epi_fifo,
  input  wire  [PARA_USB2_NEP1-1:0][31:0]   i_epo_dma,
  input  wire  [PARA_USB2_NHC-1:0][31:0]    i_hc_ctrl,
  input  wire  [PARA_USB2_NHC-1:0][31:0]    i_hc_xfer,
  input  wire  [PARA_USB2_NHC-1:0][31:0]    i_hc_dma,

  // Channel halt set by hardware, received data pending in CLK-PHY (synchronized level) and the
  // idle status of the two engines with the pulses of their busy-to-idle changes
  input  wire  [PARA_USB2_NHC-1:0]          i_hc_halt_set,
  input  wire                               i_rx_pend,
  output logic                              o_rx_idle,
  output logic                              o_tx_idle,
  output logic                              o_evt_rx_idle,
  output logic                              o_evt_tx_idle,

  // Buffer address updates (hardware load of the rwi address fields)
  output logic [31:0]                       o_ld_addr,
  output logic [PARA_USB2_NEP1-1:0]         o_ld_epi_we,
  output logic [PARA_USB2_NEP1-1:0]         o_ld_epo_we,
  output logic [PARA_USB2_NHC-1:0]          o_ld_hc_we,

  // Bus port requests, responses and events (through m_usb2_cdc_fifo)
  output logic                              o_rq_vld,
  output logic [2:0]                        o_rq_op,
  output logic [4:0]                        o_rq_q,
  output logic [LPARA_ROW_W-1:0]            o_rq_data,
  input  wire                               i_rq_rdy,
  input  wire                               i_rs_vld,
  input  wire  [LPARA_ROW_W-1:0]            i_rs_data,
  output logic                              o_rs_pop,
  input  wire                               i_ev_vld,
  input  wire  [1:0]                        i_ev_type,
  input  wire  [4:0]                        i_ev_q,
  input  wire  [16:0]                       i_ev_val,
  output logic                              o_ev_pop,

  // AXI4 write channels
  output logic [PARA_USB2_AXI_ID_W-1:0]     o_axim_awid,
  output logic [PARA_USB2_AXI_ADDR_W-1:0]   o_axim_awaddr,
  output logic [7:0]                        o_axim_awlen,
  output logic [2:0]                        o_axim_awsize,
  output logic [1:0]                        o_axim_awburst,
  output logic [3:0]                        o_axim_awcache,
  output logic [2:0]                        o_axim_awprot,
  output logic                              o_axim_awvalid,
  input  wire                               i_axim_awready,
  output logic [PARA_USB2_AXI_DATA_W-1:0]   o_axim_wdata,
  output logic [PARA_USB2_AXI_DATA_W/8-1:0] o_axim_wstrb,
  output logic                              o_axim_wlast,
  output logic                              o_axim_wvalid,
  input  wire                               i_axim_wready,
  input  wire  [PARA_USB2_AXI_ID_W-1:0]     i_axim_bid,
  input  wire  [1:0]                        i_axim_bresp,
  input  wire                               i_axim_bvalid,
  output logic                              o_axim_bready,

  // AXI4 read channels
  output logic [PARA_USB2_AXI_ID_W-1:0]     o_axim_arid,
  output logic [PARA_USB2_AXI_ADDR_W-1:0]   o_axim_araddr,
  output logic [7:0]                        o_axim_arlen,
  output logic [2:0]                        o_axim_arsize,
  output logic [1:0]                        o_axim_arburst,
  output logic [3:0]                        o_axim_arcache,
  output logic [2:0]                        o_axim_arprot,
  output logic                              o_axim_arvalid,
  input  wire                               i_axim_arready,
  input  wire  [PARA_USB2_AXI_ID_W-1:0]     i_axim_rid,
  input  wire  [PARA_USB2_AXI_DATA_W-1:0]   i_axim_rdata,
  input  wire  [1:0]                        i_axim_rresp,
  input  wire                               i_axim_rlast,
  input  wire                               i_axim_rvalid,
  output logic                              o_axim_rready,

  // Error pulses to the interrupt block
  output logic                              o_axi_err,
  output logic                              o_dma_err
);

  // FSM states of the receive drain (AXI write side).
  typedef enum logic [3:0] {
    ENUM_ST_R_IDLE = 4'd0,
    ENUM_ST_R_AW   = 4'd1,
    ENUM_ST_R_W    = 4'd2,
    ENUM_ST_R_B    = 4'd3,
    ENUM_ST_R_UPD  = 4'd4,
    ENUM_ST_R_POP  = 4'd5,
    ENUM_ST_R_DAR  = 4'd6,
    ENUM_ST_R_DRD  = 4'd7,
    ENUM_ST_R_WBA  = 4'd8,
    ENUM_ST_R_WBW  = 4'd9,
    ENUM_ST_R_WBB  = 4'd10
  } rx_state_type_def;

  // FSM states of the transmit fill (AXI read side).
  typedef enum logic [3:0] {
    ENUM_ST_T_IDLE = 4'd0,
    ENUM_ST_T_CRED = 4'd1,
    ENUM_ST_T_AR   = 4'd2,
    ENUM_ST_T_R    = 4'd3,
    ENUM_ST_T_CM   = 4'd4,
    ENUM_ST_T_UPD  = 4'd5,
    ENUM_ST_T_DAR  = 4'd6,
    ENUM_ST_T_DRD  = 4'd7,
    ENUM_ST_T_WBA  = 4'd8,
    ENUM_ST_T_WBW  = 4'd9,
    ENUM_ST_T_WBB  = 4'd10
  } tx_state_type_def;

  // Internal signal declarations
  rx_state_type_def                           reg_fsm_rx_current_state;
  rx_state_type_def                           w_fsm_rx_nxt_state;
  tx_state_type_def                           reg_fsm_tx_current_state;
  tx_state_type_def                           w_fsm_tx_nxt_state;
  logic [4:0]                                 reg_evq_tag [LPARA_EVQ_N];
  logic [11:0]                                reg_evq_len [LPARA_EVQ_N];
  logic [LPARA_EVQ_W-1:0]                     reg_evq_rd;
  logic [LPARA_EVQ_W-1:0]                     reg_evq_wr;
  logic [LPARA_EVQ_W:0]                       reg_evq_cnt;
  logic [LPARA_NQ-1:0][LPARA_CW-1:0]          reg_credit;
  logic [LPARA_NQ-1:0][LPARA_CW-1:0]          w_q_size;
  logic [4:0]                                 reg_r_tag;
  logic [11:0]                                reg_r_len;
  logic [16:0]                                reg_r_left;
  logic [16:0]                                reg_r_rq_left;
  logic [PARA_USB2_AXI_ADDR_W-1:0]            reg_r_addr;
  logic [8:0]                                 reg_r_nb;
  logic [8:0]                                 reg_r_beat;
  logic [2:0]                                 reg_r_outst;
  logic [31:0]                                reg_ld_addr;
  logic [PARA_USB2_NEP1-1:0]                  reg_ld_epi_we;
  logic [PARA_USB2_NEP1-1:0]                  reg_ld_epo_we;
  logic [PARA_USB2_NHC-1:0]                   reg_ld_hc_we;
  logic [LPARA_NS-1:0]                        reg_live;
  logic [LPARA_NS-1:0][18:0]                  reg_rem;
  logic [PARA_USB2_NEP1-1:0]                  reg_en_i_d;
  logic [PARA_USB2_NHC-1:0]                   reg_en_h_d;
  logic [PARA_USB2_NEP1-1:0]                  reg_dis_i_d;
  logic [PARA_USB2_NHC-1:0]                   reg_dis_h_d;
  logic [5:0]                                 reg_cand;
  logic [5:0]                                 reg_rr;
  logic [5:0]                                 w_rr_nxt;
  logic [5:0]                                 w_cand_nxt;
  logic                                       w_ep0_first;
  logic [5:0]                                 reg_t_slot;
  logic                                       reg_t_abort;
  logic                                       w_t_abort;
  logic [1:0][3:0]                            reg_own;
  logic [LPARA_NS-1:0]                        w_arm;
  logic [LPARA_NS-1:0]                        w_cancel;
  logic [LPARA_NS-1:0]                        w_role_msk;
  logic [LPARA_NQ-1:0]                        reg_fl_send;
  logic [LPARA_NQ-1:0]                        reg_fl_out;
  logic [LPARA_NQ-1:0]                        reg_fl_wait;
  logic                                       reg_fl_armed;
  logic [4:0]                                 reg_fl_q;
  logic [LPARA_NQ-1:0]                        w_fl_req;
  logic [LPARA_NQ-1:0]                        w_fl_ack;
  logic [LPARA_NQ-1:0]                        w_fl_gnt;
  logic [PARA_USB2_NHC-1:0]                   w_hc_per;
  logic [PARA_USB2_NHC-1:0][4:0]              w_hc_q;
  logic                                       w_f_want;
  logic [4:0]                                 w_f_q;
  logic                                       w_sel_f;
  logic                                       w_gnt_f;
  logic                                       w_c_host;
  logic [3:0]                                 w_c_idx;
  logic [31:0]                                w_c_ctrl;
  logic [31:0]                                w_c_addr;
  logic                                       w_c_per;
  logic [4:0]                                 w_c_q;
  logic [11:0]                                w_c_len;
  logic [16:0]                                w_c_rows;
  logic                                       w_c_empty;
  logic                                       w_c_own_ok;
  logic                                       w_c_ok;
  logic                                       w_pick;
  logic                                       reg_core_d;
  logic                                       w_core_off;
  logic                                       w_job_off;
  logic                                       w_rx_go;
  logic [6:0]                                 reg_miss;
  logic                                       reg_rx_idle_d;
  logic                                       reg_tx_idle_d;
  logic                                       reg_evt_rx_idle;
  logic                                       reg_evt_tx_idle;
  logic                                       reg_t_host;
  logic [4:0]                                 reg_t_idx;
  logic [4:0]                                 reg_t_q;
  logic [PARA_USB2_AXI_ADDR_W-1:0]            reg_t_addr;
  logic [18:0]                                reg_t_rem;
  logic [10:0]                                reg_t_mps;
  logic [11:0]                                reg_t_len;
  logic [16:0]                                reg_t_rows;
  logic [16:0]                                reg_t_left;
  logic                                       reg_rq_pref;
  logic                                       reg_fl_d;
  logic                                       reg_frx;
  logic                                       w_frx_gnt;
  logic [LPARA_NQ-1:0]                        w_fl_rdy;
  logic                                       reg_axi_err;
  logic                                       reg_dma_err;
  logic [63:0]                                w_r_base64;
  logic [63:0]                                w_t_base64;
  logic [PARA_USB2_AXI_ADDR_W-1:0]            w_r_base;
  logic [11:0]                                w_r_len_head;
  logic [4:0]                                 w_r_tag_head;
  logic [16:0]                                w_r_rows_head;
  logic [8:0]                                 w_burst_w;
  logic [8:0]                                 w_burst_r;
  logic [11:0]                                reg_aw_cfg;
  logic [11:0]                                reg_ar_cfg;
  logic [8:0]                                 w_r_4k;
  logic [10:0]                                w_r_4k_wide;
  logic [10:0]                                w_t_4k_wide;
  logic [8:0]                                 w_r_nb_calc;
  logic [8:0]                                 w_t_4k;
  logic [8:0]                                 w_t_nb_calc;
  logic                                       w_r_want;
  logic [2:0]                                 w_r_op;
  logic                                       w_t_want;
  logic [2:0]                                 w_t_op;
  logic                                       w_sel_t;
  logic                                       w_sel_r;
  logic                                       w_grant_t;
  logic                                       w_grant_r;
  logic [LPARA_BYTES-1:0]                     w_wstrb;
  logic [3:0]                                 w_last_bytes;
  logic [11:0]                                w_t_len_calc;
  logic [16:0]                                w_t_rows_calc;
  logic                                       w_rx_upd;
  logic                                       w_tx_upd;
  logic [PARA_USB2_AXI_ADDR_W-1:0]            w_t_addr_nxt;
  logic [PARA_USB2_AXI_ADDR_W-1:0]            w_r_addr_nxt;
  logic                                       w_sg;
  logic [31:0]                                reg_r_dp;
  logic [31:0]                                reg_t_dp;
  logic [31:0]                                reg_d_w0;
  logic [7:0]                                 reg_r_dctl;
  logic [7:0]                                 reg_t_dctl;
  logic [15:0]                                reg_r_dorg;
  logic [15:0]                                reg_t_dorg;
  logic [15:0]                                w_wb_notx;
  logic                                       reg_d_beat;
  logic                                       reg_d_rerr;
  logic                                       w_r_skip;
  logic                                       w_d_rerr;
  logic                                       reg_t_derr;
  logic                                       reg_t_zlen;
  logic                                       reg_r_ovf;
  logic                                       reg_t_dv;
  logic [10:0]                                reg_t_dlen;
  logic [10:0]                                w_t_cap;
  logic [63:0]                                w_rdata64;
  logic [31:0]                                w_d_w0;
  logic [31:0]                                w_d_w1;
  logic [63:0]                                w_d_addr64;
  logic                                       w_desc_rd;
  logic                                       w_desc_last;
  logic                                       w_d_ovf;
  logic                                       w_d_rx_bad;
  logic                                       w_r_win_bad;
  logic                                       w_r_tag_bad;
  logic                                       w_r_bad;
  logic                                       w_t_win_bad;
  logic                                       w_t_win_hit;
  logic                                       w_t_cfg_bad;
  logic                                       w_r_algn_bad;
  logic                                       w_t_algn_bad;
  logic [32:0]                                w_r_win_end;
  logic [32:0]                                w_d_win_end;
  logic [32:0]                                w_r_len_up;
  logic [32:0]                                w_d_len_up;
  logic [32:0]                                w_t_len_up;
  logic [32:0]                                w_row_msk;
  logic [32:0]                                w_t_win_end;
  logic [31:0]                                w_t_win_start;
  logic [32:0]                                w_win_top;
  logic                                       reg_halt;
  logic                                       reg_win_err;
  logic                                       reg_t_werr;
  logic                                       w_rx_dph;
  logic                                       w_tx_dph;
  logic                                       w_rx_dph_rd;
  logic                                       w_tx_dph_rd;
  logic                                       w_rx_wb;
  logic                                       w_tx_wb;
  logic                                       w_rx_ar_busy;
  logic                                       w_tx_ar_busy;
  logic                                       w_rx_aw_busy;
  logic                                       w_tx_aw_busy;
  logic                                       w_tx_pre_ar;
  logic                                       w_tx_pre_wb;
  logic                                       w_rx_gate;
  logic                                       w_wb_a;
  logic                                       w_wb_w;
  logic                                       w_wb_b;
  logic                                       w_dar;
  logic                                       w_t_rbeat;
  logic [31:0]                                w_wb_dp;
  logic [31:0]                                w_wb_w1;
  logic [31:0]                                w_dar_dp;
  logic [63:0]                                w_wb_a64;
  logic [63:0]                                w_wb_d64;
  logic [63:0]                                w_dar64;
  logic [7:0]                                 w_wb_s8;

  // AXI attributes of each address channel (BUG-067, DEC-057): a copy of u2_dma_cfg[11:0]
  // (burst_len, axi_cache, axi_prot) that follows the register except while an address waits for
  // READY, so AxLEN, AxCACHE and AxPROT stay stable until the handshake; a new value applies to the
  // next address. Reset values are those of the register.
  always_ff @(posedge i_clk_bus, negedge i_rst_n_bus) begin : p_ff_axcfg
    if (!i_rst_n_bus) begin
      reg_aw_cfg <= 12'h010;
      reg_ar_cfg <= 12'h010;
    end else begin
      if (~(o_axim_awvalid & ~i_axim_awready))
        reg_aw_cfg <= i_dma_cfg[11:0];
      if (~(o_axim_arvalid & ~i_axim_arready))
        reg_ar_cfg <= i_dma_cfg[11:0];
    end
  end

  // Burst length of each channel, clamped to 1 to 16 beats.
  assign w_burst_w = (reg_aw_cfg[4:0] == 5'd0) ? 9'd1 :
                     (({27'd0, reg_aw_cfg[4:0]} > LPARA_BURST_MAX) ? LPARA_BURST_MAX[8:0] : {4'd0, reg_aw_cfg[4:0]});
  // Read channel: the same clamp on its own copy.
  assign w_burst_r = (reg_ar_cfg[4:0] == 5'd0) ? 9'd1 :
                     (({27'd0, reg_ar_cfg[4:0]} > LPARA_BURST_MAX) ? LPARA_BURST_MAX[8:0] : {4'd0, reg_ar_cfg[4:0]});

  // Head packet of the event queue: the tag, the length, its rows and the buffer address.
  assign w_r_len_head  = reg_evq_len[reg_evq_rd];
  assign w_r_tag_head  = reg_evq_tag[reg_evq_rd];
  assign w_r_rows_head = ({5'd0, w_r_len_head} + LPARA_BYTES[16:0] - 17'd1) >> LPARA_BSH;
  assign w_r_base64    = {i_dma_hi, (i_role_host ? i_hc_dma[w_r_tag_head[3:0]] : i_epo_dma[w_r_tag_head[3:0]])};
  assign w_r_base      = w_r_base64[PARA_USB2_AXI_ADDR_W-1:0];
  assign w_t_base64    = {i_dma_hi, w_c_addr};

  // Event stream of the FIFO manager: packet events go to the queue, credits to the counters.
  assign o_ev_pop = i_ev_vld;

  assign w_r_4k_wide = 11'((13'd4096 - {1'b0, reg_r_addr[11:0]}) >> LPARA_BSH);
  assign w_t_4k_wide = 11'((13'd4096 - {1'b0, reg_t_addr[11:0]}) >> LPARA_BSH);

  // Receive burst: the CSR limit, the beats left and the beats up to the next 4 KB boundary.
  always_comb begin : p_com_rburst
    w_r_4k      = (w_r_4k_wide > 11'd16) ? 9'd16 : w_r_4k_wide[8:0];
    w_r_nb_calc = w_burst_w;
    if (reg_r_left < {8'd0, w_r_nb_calc})
      w_r_nb_calc = reg_r_left[8:0];
    if (w_r_4k < w_r_nb_calc)
      w_r_nb_calc = w_r_4k;
  end

  // Write strobes: the last beat of the packet keeps only the bytes that belong to the length.
  always_comb begin : p_com_wstrb
    w_last_bytes = reg_r_len[3:0] & (LPARA_BYTES[3:0] - 4'd1);
    if (w_last_bytes == 4'd0)
      w_last_bytes = LPARA_BYTES[3:0];
    w_wstrb = '1;
    if (reg_r_left == 17'd1) begin
      w_wstrb = '0;
      for (int idx = 0; idx < LPARA_BYTES; idx++) begin
        if (idx < w_last_bytes)
          w_wstrb[idx] = 1'b1;
      end
    end
  end

  // Scatter-gather mode: the build option and the CSR bit (change the bit only while idle). The two
  // engines share the AXI channels only for the descriptors: the receive drain reads a descriptor
  // on the read channels and writes it back on the write channels, the transmit fill the same. An
  // engine starts a packet only when the other one does not hold the channels; the transmit fill
  // has the priority when both start in the same cycle, and a write-back of the transmit fill
  // waits in its own state until the receive drain has finished its packet.
  assign w_sg         = (PARA_USB2_SG_EN != 32'd0) & i_sg_mode;
  assign w_rx_dph_rd  = (reg_fsm_rx_current_state == ENUM_ST_R_DRD);
  assign w_tx_dph_rd  = (reg_fsm_tx_current_state == ENUM_ST_T_DRD);
  assign w_rx_dph     = (reg_fsm_rx_current_state == ENUM_ST_R_DAR) | w_rx_dph_rd;
  assign w_tx_dph     = (reg_fsm_tx_current_state == ENUM_ST_T_DAR) | w_tx_dph_rd;
  assign w_rx_wb      = (reg_fsm_rx_current_state == ENUM_ST_R_WBA) | (reg_fsm_rx_current_state == ENUM_ST_R_WBW) |
                        (reg_fsm_rx_current_state == ENUM_ST_R_WBB);
  assign w_tx_wb      = (reg_fsm_tx_current_state == ENUM_ST_T_WBA) | (reg_fsm_tx_current_state == ENUM_ST_T_WBW) |
                        (reg_fsm_tx_current_state == ENUM_ST_T_WBB);
  assign w_rx_ar_busy = w_rx_dph;
  assign w_tx_ar_busy = (reg_fsm_tx_current_state == ENUM_ST_T_AR) | (reg_fsm_tx_current_state == ENUM_ST_T_R) |
                        w_tx_dph;
  assign w_rx_aw_busy = w_rx_dph | w_rx_wb | (reg_fsm_rx_current_state == ENUM_ST_R_AW) |
                        (reg_fsm_rx_current_state == ENUM_ST_R_W) | (reg_fsm_rx_current_state == ENUM_ST_R_B);
  assign w_tx_aw_busy = w_tx_wb;
  assign w_tx_pre_ar  = (w_fsm_tx_nxt_state == ENUM_ST_T_AR) | (w_fsm_tx_nxt_state == ENUM_ST_T_DAR);
  assign w_tx_pre_wb  = (w_fsm_tx_nxt_state == ENUM_ST_T_WBA);
  assign w_rx_gate    = ~w_tx_ar_busy & ~w_tx_pre_ar & ~w_tx_aw_busy & ~w_tx_pre_wb;

  // Descriptor read: word 0 is the buffer address, word 1 {done, overflow, ..., length}.
  assign w_rdata64   = 64'(i_axim_rdata);
  assign w_d_w0      = (PARA_USB2_AXI_DATA_W == 32'd64) ? w_rdata64[31:0] : reg_d_w0;
  assign w_d_w1      = (PARA_USB2_AXI_DATA_W == 32'd64) ? w_rdata64[63:32] : w_rdata64[31:0];
  assign w_d_addr64  = {i_dma_hi, w_d_w0};
  assign w_desc_rd   = (w_rx_dph_rd | w_tx_dph_rd) & i_axim_rvalid;
  assign w_desc_last = w_desc_rd & i_axim_rlast;
  // Error response on any beat of the descriptor read (valid with w_desc_last).
  assign w_d_rerr    = (reg_d_beat & reg_d_rerr) | (i_axim_rresp != 2'b00);
  assign w_d_ovf     = (w_d_w1[15:0] < {4'd0, reg_r_len});
  // DMA address window (REQ-IF-014, BUG-008): a buffer or a descriptor must lie between i_win_base
  // and i_win_lim (low 32 bits; the high word of every address is u2_dma_hi). The end of the
  // object is compared in 33 bits so that a wrap past the top of the word is also a violation.
  // The end is that of the AXI address range: the length rounded up to whole beats (BUG-068,
  // DEC-058), since a read burst fetches every byte of its last beat.
  assign w_row_msk   = 33'(LPARA_BYTES - 32'd1);
  assign w_r_len_up  = ({21'd0, w_r_len_head} + w_row_msk) & ~w_row_msk;
  assign w_d_len_up  = ({21'd0, reg_r_len} + w_row_msk) & ~w_row_msk;
  assign w_t_len_up  = ({21'd0, w_t_len_calc} + w_row_msk) & ~w_row_msk;
  assign w_win_top   = {1'b0, i_win_lim} + 33'd1;
  assign w_r_win_end = {1'b0, w_r_base64[31:0]} + (w_sg ? 33'(LPARA_DESC_SZ) : w_r_len_up);
  assign w_r_win_bad = i_win_en & ((w_r_base64[31:0] < i_win_base) | (w_r_base64[31:0] > i_win_lim) |
                                   (w_r_win_end > w_win_top));
  // A packet whose tag names no OUT endpoint or host channel of the current role (a role change
  // with packets still queued, DEC-059) is dropped and reported like a window violation.
  assign w_r_tag_bad = i_role_host ? ({27'd0, w_r_tag_head} >= PARA_USB2_NHC) :
                                     ({27'd0, w_r_tag_head} >= PARA_USB2_NEP1);
  // A buffer must start on a beat and a descriptor on 8 bytes (REQ-IF-006, section 9): a misaligned
  // address is refused before any AXI access like a window violation, with or without win_en
  // (BUG-070, DEC-061, ERR-020). Buffers advance by whole beats and descriptors by 8, so the start
  // address is the only one to check.
  assign w_r_algn_bad = w_sg ? (w_r_base64[2:0] != 3'd0) : ((w_r_base64[31:0] & w_row_msk[31:0]) != 32'd0);
  // Packet dropped at the pick: outside the window, with a tag out of range or misaligned.
  assign w_r_bad     = w_r_win_bad | w_r_tag_bad | w_r_algn_bad;
  // Released at the pick without AXI access: a bad packet, or a zero-length packet in buffer mode.
  // In scatter-gather mode a zero-length packet consumes its descriptor (BUG-072, DEC-063).
  assign w_r_skip    = w_r_bad | ((w_r_rows_head == 17'd0) & ~w_sg);
  // Window of a receive descriptor buffer and of the transmit fill (buffer or descriptor).
  assign w_d_win_end = {1'b0, w_d_w0} + w_d_len_up;
  // The buffer of a zero-length packet is never accessed, so it is not checked (BUG-072).
  assign w_d_rx_bad  = (reg_r_len != 12'd0) &
                       (w_d_ovf | (i_win_en & ((w_d_w0 < i_win_base) | (w_d_win_end > w_win_top))) |
                        ((w_d_w0 & w_row_msk[31:0]) != 32'd0));
  assign w_t_win_start = (w_sg & ~reg_t_dv) ? reg_t_dp : reg_t_addr[31:0];
  assign w_t_win_end = {1'b0, w_t_win_start} + ((w_sg & ~reg_t_dv) ? 33'(LPARA_DESC_SZ) : w_t_len_up);
  assign w_t_win_bad = i_win_en & ((w_t_win_start < i_win_base) | (w_t_win_start > i_win_lim) |
                                   (w_t_win_end > w_win_top));
  // A job whose maximum packet size is 0 has bytes left but packets of 0 bytes: it is a
  // configuration error, ended before any AXI access like a window violation (BUG-066, DEC-056).
  assign w_t_cfg_bad = (reg_t_mps == 11'd0);
  // Misaligned descriptor pointer (8 bytes) or buffer (one beat) of the transmit fill (BUG-070).
  assign w_t_algn_bad = (w_sg & ~reg_t_dv) ? (reg_t_dp[2:0] != 3'd0) :
                                            ((reg_t_addr[31:0] & w_row_msk[31:0]) != 32'd0);
  // Error response on the descriptor read of the transmit fill: the job ends like a window
  // violation of the descriptor pointer, before any buffer access and without a write-back (BUG-071).
  assign w_t_win_hit = (reg_fsm_tx_current_state == ENUM_ST_T_CRED) & (reg_t_rem != 19'd0) &
                       (w_t_win_bad | w_t_cfg_bad | w_t_algn_bad | reg_t_derr | reg_t_zlen) & ~w_t_abort;
  // Descriptor read address: the receive drain or the transmit fill, whichever is in its DAR state.
  assign w_dar       = (reg_fsm_rx_current_state == ENUM_ST_R_DAR) | (reg_fsm_tx_current_state == ENUM_ST_T_DAR);
  assign w_dar_dp    = (reg_fsm_rx_current_state == ENUM_ST_R_DAR) ? reg_r_dp : reg_t_dp;
  assign w_dar64     = {i_dma_hi, w_dar_dp};

  // Descriptor write-back: the done flag and the length, one beat on the lane of word 1.
  assign w_wb_a      = (reg_fsm_rx_current_state == ENUM_ST_R_WBA) |
                       ((reg_fsm_tx_current_state == ENUM_ST_T_WBA) & ~w_rx_aw_busy);
  assign w_wb_w      = (reg_fsm_rx_current_state == ENUM_ST_R_WBW) | (reg_fsm_tx_current_state == ENUM_ST_T_WBW);
  assign w_wb_b      = (reg_fsm_rx_current_state == ENUM_ST_R_WBB) | (reg_fsm_tx_current_state == ENUM_ST_T_WBB);
  assign w_wb_dp     = w_rx_wb ? reg_r_dp : reg_t_dp;
  assign w_wb_a64    = {i_dma_hi, w_wb_dp + LPARA_DESC_OFF};
  assign w_wb_notx   = w_rx_wb ? (reg_r_ovf ? reg_r_dorg : (reg_r_dorg - {4'd0, reg_r_len})) :
                                 (reg_t_dorg - {4'd0, reg_t_len});
  assign w_wb_w1     = w_rx_wb ? {5'd0, ((w_wb_notx != 16'd0) & ~reg_r_ovf), reg_r_ovf, 1'b1, reg_r_dctl, w_wb_notx} :
                                 {5'd0, ((w_wb_notx != 16'd0) & ~reg_t_werr), reg_t_werr, 1'b1, reg_t_dctl, w_wb_notx};
  assign w_wb_d64    = (PARA_USB2_AXI_DATA_W == 32'd64) ? {w_wb_w1, 32'd0} : {32'd0, w_wb_w1};
  assign w_wb_s8     = (PARA_USB2_AXI_DATA_W == 32'd64) ? 8'hF0 : 8'h0F;

  // AXI write channels follow the state of the receive drain (and the write-backs).
  assign o_axim_awid    = '0;
  assign o_axim_awaddr  = w_wb_a ? w_wb_a64[PARA_USB2_AXI_ADDR_W-1:0] : reg_r_addr;
  assign o_axim_awlen   = w_wb_a ? 8'd0 : (w_r_nb_calc[7:0] - 8'd1);
  assign o_axim_awsize  = LPARA_BSH[2:0];
  assign o_axim_awburst = 2'b01;
  assign o_axim_awcache = reg_aw_cfg[8:5];
  assign o_axim_awprot  = reg_aw_cfg[11:9];
  assign o_axim_awvalid = (reg_fsm_rx_current_state == ENUM_ST_R_AW) | w_wb_a;
  assign o_axim_wdata   = w_wb_w ? w_wb_d64[PARA_USB2_AXI_DATA_W-1:0] : i_rs_data;
  assign o_axim_wstrb   = w_wb_w ? w_wb_s8[PARA_USB2_AXI_DATA_W/8-1:0] : w_wstrb;
  assign o_axim_wlast   = w_wb_w | (reg_r_beat == (reg_r_nb - 9'd1));
  assign o_axim_wvalid  = ((reg_fsm_rx_current_state == ENUM_ST_R_W) & i_rs_vld) | w_wb_w;
  assign o_rs_pop       = (reg_fsm_rx_current_state == ENUM_ST_R_W) & i_rs_vld & i_axim_wready;
  assign o_axim_bready  = (reg_fsm_rx_current_state == ENUM_ST_R_B) | w_wb_b;

  // A received packet is drained only while no soft reset is requested; the soft reset waits
  // until both engines are at rest (DEC-053).
  assign w_rx_go = (reg_evq_cnt != '0) & i_dma_en & i_core_en & ~reg_halt & ~i_soft_busy & ~reg_frx;
  assign o_quiet = (reg_fsm_rx_current_state == ENUM_ST_R_IDLE) &
                   (reg_fsm_tx_current_state == ENUM_ST_T_IDLE);

  // Part 1, sequential: the state of the receive drain.
  always_ff @(posedge i_clk_bus, negedge i_rst_n_bus) begin : p_ff_fsm_rx
    if (!i_rst_n_bus)
      reg_fsm_rx_current_state <= ENUM_ST_R_IDLE;
    else
      reg_fsm_rx_current_state <= w_fsm_rx_nxt_state;
  end

  // Part 2, combinational: next state of the receive drain.
  always_comb begin : p_com_fsm_rx_nxt
    w_fsm_rx_nxt_state = reg_fsm_rx_current_state;
    case (reg_fsm_rx_current_state)
      ENUM_ST_R_IDLE: begin
        casez ({w_rx_go,
                w_r_skip, w_sg, w_rx_gate})
          4'b11??: w_fsm_rx_nxt_state = ENUM_ST_R_POP;
          4'b1011: w_fsm_rx_nxt_state = ENUM_ST_R_DAR;
          4'b100?: w_fsm_rx_nxt_state = ENUM_ST_R_AW;
          default: w_fsm_rx_nxt_state = ENUM_ST_R_IDLE;
        endcase
      end
      ENUM_ST_R_DAR: begin
        if (i_axim_arready)
          w_fsm_rx_nxt_state = ENUM_ST_R_DRD;
      end
      ENUM_ST_R_DRD: begin
        // A descriptor read with an error response is not used: the packet is dropped (BUG-071).
        if (w_desc_last)
          // A zero-length packet has no data burst: write-back only (BUG-072).
          w_fsm_rx_nxt_state = w_d_rerr ? ENUM_ST_R_POP :
                               ((w_d_rx_bad | (reg_r_len == 12'd0)) ? ENUM_ST_R_WBA : ENUM_ST_R_AW);
      end
      ENUM_ST_R_WBA: begin
        if (i_axim_awready)
          w_fsm_rx_nxt_state = ENUM_ST_R_WBW;
      end
      ENUM_ST_R_WBW: begin
        if (i_axim_wready)
          w_fsm_rx_nxt_state = ENUM_ST_R_WBB;
      end
      ENUM_ST_R_WBB: begin
        if (i_axim_bvalid)
          w_fsm_rx_nxt_state = ENUM_ST_R_UPD;
      end
      ENUM_ST_R_AW: begin
        if (i_axim_awready)
          w_fsm_rx_nxt_state = ENUM_ST_R_W;
      end
      ENUM_ST_R_W: begin
        if (o_rs_pop & o_axim_wlast)
          w_fsm_rx_nxt_state = ENUM_ST_R_B;
      end
      ENUM_ST_R_B: begin
        if (i_axim_bvalid)
          w_fsm_rx_nxt_state = (reg_r_left == 17'd0) ? (w_sg ? ENUM_ST_R_WBA : ENUM_ST_R_UPD) : ENUM_ST_R_AW;
      end
      ENUM_ST_R_UPD: begin
        w_fsm_rx_nxt_state = ENUM_ST_R_POP;
      end
      ENUM_ST_R_POP: begin
        if (w_grant_r)
          w_fsm_rx_nxt_state = ENUM_ST_R_IDLE;
      end
      default: w_fsm_rx_nxt_state = ENUM_ST_R_IDLE;
    endcase
  end

  // Receive drain registers: the packet in progress, beat counters and the read request counters.
  always_ff @(posedge i_clk_bus, negedge i_rst_n_bus) begin : p_ff_rx
    if (!i_rst_n_bus) begin
      reg_r_tag     <= 5'd0;
      reg_r_len     <= 12'd0;
      reg_r_left    <= 17'd0;
      reg_r_rq_left <= 17'd0;
      reg_r_addr    <= '0;
      reg_r_nb      <= 9'd0;
      reg_r_beat    <= 9'd0;
      reg_r_outst   <= 3'd0;
      reg_r_dp      <= 32'd0;
      reg_r_ovf     <= 1'b0;
      reg_r_dctl    <= 8'd0;
      reg_r_dorg    <= 16'd0;
    end else begin
      if ((reg_fsm_rx_current_state == ENUM_ST_R_IDLE) & w_rx_go) begin
        reg_r_tag     <= w_r_tag_head;
        reg_r_len     <= w_r_len_head;
        reg_r_left    <= w_r_rows_head;
        reg_r_rq_left <= w_r_rows_head;
        reg_r_addr    <= w_r_base;
        reg_r_outst   <= 3'd0;
        reg_r_dp      <= w_r_base64[31:0];
        reg_r_ovf     <= 1'b0;
      end
      if ((reg_fsm_rx_current_state == ENUM_ST_R_DRD) & w_desc_last) begin
        reg_r_addr <= w_d_addr64[PARA_USB2_AXI_ADDR_W-1:0];
        reg_r_ovf  <= w_d_rx_bad;
        reg_r_dctl <= w_d_w1[23:16];
        reg_r_dorg <= w_d_w1[15:0];
        if (w_d_rx_bad) begin
          reg_r_left    <= 17'd0;
          reg_r_rq_left <= 17'd0;
        end
      end
      if ((reg_fsm_rx_current_state == ENUM_ST_R_WBB) & i_axim_bvalid)
        reg_r_dp <= reg_r_dp + 32'd8;
      if (reg_fsm_rx_current_state == ENUM_ST_R_AW) begin
        reg_r_nb   <= w_r_nb_calc;
        reg_r_beat <= 9'd0;
      end
      if (o_rs_pop) begin
        reg_r_beat <= reg_r_beat + 9'd1;
        reg_r_left <= reg_r_left - 17'd1;
        reg_r_addr <= reg_r_addr + (PARA_USB2_AXI_ADDR_W)'(LPARA_BYTES);
      end
      if (w_grant_r & (w_r_op == LPARA_OP_RD[2:0])) begin
        reg_r_rq_left <= reg_r_rq_left - 17'd1;
        if (!o_rs_pop)
          reg_r_outst <= reg_r_outst + 3'd1;
      end else if (o_rs_pop) begin
        reg_r_outst <= reg_r_outst - 3'd1;
      end
    end
  end

  // Descriptor beat capture: the first beat holds word 0 (the only beat on a 64-bit bus). An error
  // response on any beat makes the whole descriptor invalid (BUG-071, DEC-062, section 10.1.8).
  always_ff @(posedge i_clk_bus, negedge i_rst_n_bus) begin : p_ff_desc
    if (!i_rst_n_bus) begin
      reg_d_w0   <= 32'd0;
      reg_d_beat <= 1'b0;
      reg_d_rerr <= 1'b0;
    end else if (w_desc_rd) begin
      if (!reg_d_beat)
        reg_d_w0 <= i_axim_rdata[31:0];
      reg_d_rerr <= w_d_rerr;
      reg_d_beat <= ~i_axim_rlast & ~reg_d_beat;
    end
  end

  // Event queue and credit counters: a packet event is queued, a credit event adds rows to the
  // queue credit, and the transmit fill takes rows away. The credit restarts at the queue size
  // while the core is off and on the FLUSHED event of the queue.
  always_comb begin : p_com_qsize
    w_q_size = '0;
    for (int idx = 0; idx < PARA_USB2_NEP1; idx++) begin
      w_q_size[idx + 1] = {1'b0, i_epi_fifo[idx][31:16]} >> LPARA_SH;
    end
    for (int idx = 0; idx < LPARA_NQ - LPARA_HQ_NP; idx++) begin
      if (PARA_USB2_HOST_CHQ_EN != 32'd0)
        w_q_size[LPARA_HQ_NP + idx] = (LPARA_CW)'(PARA_USB2_HOST_CHQ_WORDS >> LPARA_SH);
      else
        w_q_size[LPARA_HQ_NP + idx] = (idx == 0) ? ({1'b0, i_fifo_hnp[31:16]} >> LPARA_SH) :
                                                   ({1'b0, i_fifo_hpt[31:16]} >> LPARA_SH);
    end
  end

  always_ff @(posedge i_clk_bus, negedge i_rst_n_bus) begin : p_ff_evq
    if (!i_rst_n_bus) begin
      reg_evq_rd  <= '0;
      reg_evq_wr  <= '0;
      reg_evq_cnt <= '0;
      reg_credit  <= '0;
      for (int idx = 0; idx < LPARA_EVQ_N; idx++) begin
        reg_evq_tag[idx] <= 5'd0;
        reg_evq_len[idx] <= 12'd0;
      end
    end else begin
      if (i_ev_vld & (i_ev_type == LPARA_EV_PKT[1:0])) begin
        reg_evq_tag[reg_evq_wr] <= i_ev_q;
        reg_evq_len[reg_evq_wr] <= i_ev_val[11:0];
        reg_evq_wr              <= reg_evq_wr + LPARA_ONE[LPARA_EVQ_W-1:0];
      end
      if ((reg_fsm_rx_current_state == ENUM_ST_R_POP) & w_grant_r)
        reg_evq_rd <= reg_evq_rd + LPARA_ONE[LPARA_EVQ_W-1:0];
      case ({(i_ev_vld & (i_ev_type == LPARA_EV_PKT[1:0])),
             ((reg_fsm_rx_current_state == ENUM_ST_R_POP) & w_grant_r)})
        2'b10:   reg_evq_cnt <= reg_evq_cnt + LPARA_ONE[LPARA_EVQ_W:0];
        2'b01:   reg_evq_cnt <= reg_evq_cnt - LPARA_ONE[LPARA_EVQ_W:0];
        default: reg_evq_cnt <= reg_evq_cnt;
      endcase
      // The packets these events describe are gone after a soft reset or a receive flush.
      if (i_soft_act | w_frx_gnt) begin
        reg_evq_rd  <= '0;
        reg_evq_wr  <= '0;
        reg_evq_cnt <= '0;
      end
      for (int idx = 0; idx < LPARA_NQ; idx++) begin
        if (!i_core_en | w_fl_ack[idx] | i_soft_act)
          reg_credit[idx] <= w_q_size[idx];
        else
          reg_credit[idx] <= reg_credit[idx] +
                             ((i_ev_vld & (i_ev_type == LPARA_EV_CRD[1:0]) & (i_ev_q == idx[4:0])) ?
                              i_ev_val : 17'd0) -
                             (((idx[4:0] == reg_t_q) & (reg_fsm_tx_current_state == ENUM_ST_T_UPD) &
                               ~w_rx_upd) ? reg_t_rows : 17'd0);
      end
    end
  end

  // Transmit jobs: slot n is IN endpoint n for n < PARA_USB2_NEP1, else host channel
  // n - PARA_USB2_NEP1. The rising edge of ep_en or ch_en (OUT) arms the slot; the rising edge of
  // ep_dis or ch_dis, a channel halt, a flush of its queue and the fall of core_en end it.
  always_comb begin : p_com_chan
    w_hc_per = '0;
    w_hc_q   = '0;
    for (int idx = 0; idx < PARA_USB2_NHC; idx++) begin
      w_hc_per[idx] = (i_hc_ctrl[idx][17:16] == 2'd1) | (i_hc_ctrl[idx][17:16] == 2'd3);
      if (PARA_USB2_HOST_CHQ_EN != 32'd0)
        w_hc_q[idx] = LPARA_HQ_NP[4:0] + idx[4:0];
      else
        w_hc_q[idx] = LPARA_HQ_NP[4:0] + {4'd0, w_hc_per[idx]};
    end
  end

  // The falling edge of core_en and a requested soft reset cancel every job.
  assign w_core_off = reg_core_d & ~i_core_en;
  assign w_job_off  = w_core_off | i_soft_busy;

  // Arm and cancel events of every job slot (IN endpoints, then host channels).
  always_comb begin : p_com_jobs
    w_arm      = '0;
    w_cancel   = '0;
    w_role_msk = '0;
    for (int idx = 0; idx < PARA_USB2_NEP1; idx++) begin
      w_arm[idx]      = i_epi_ctrl[idx][22] & ~reg_en_i_d[idx] & (i_epi_xfer[idx][18:0] != 19'd0);
      w_cancel[idx]   = (i_epi_ctrl[idx][21] & ~reg_dis_i_d[idx]) | w_job_off |
                        (i_fl_tx & ~reg_fl_d & ~i_role_host & (i_tx_sel == (idx[4:0] + 5'd1)));
      w_role_msk[idx] = ~i_role_host;
    end
    for (int idx = 0; idx < PARA_USB2_NHC; idx++) begin
      w_arm[PARA_USB2_NEP1 + idx]      = i_hc_ctrl[idx][31] & ~reg_en_h_d[idx] & ~i_hc_ctrl[idx][15] &
                                         (i_hc_xfer[idx][18:0] != 19'd0);
      w_cancel[PARA_USB2_NEP1 + idx]   = (i_hc_ctrl[idx][30] & ~reg_dis_h_d[idx]) | w_job_off | i_hc_halt_set[idx] |
                                         (i_fl_tx & ~reg_fl_d & i_role_host & (i_tx_sel == w_hc_q[idx]) &
                                          ((PARA_USB2_HOST_CHQ_EN != 32'd0) | (reg_own[w_hc_per[idx]] == idx[3:0])));
      w_role_msk[PARA_USB2_NEP1 + idx] = i_role_host;
    end
  end

  // Candidate rotation: the next armed slot of the active role after the last one of the round
  // robin; in device role EP0 is looked at again after every other slot.
  always_comb begin : p_com_rr
    w_rr_nxt = reg_rr;
    for (int idx = LPARA_NS - 1; idx >= 0; idx--) begin
      if (reg_live[idx] & w_role_msk[idx])
        w_rr_nxt = idx[5:0];
    end
    for (int idx = LPARA_NS - 1; idx >= 0; idx--) begin
      if (reg_live[idx] & w_role_msk[idx] & (idx[5:0] > reg_rr))
        w_rr_nxt = idx[5:0];
    end
  end

  // Next candidate: endpoint 0 first in device role, else round robin.
  assign w_ep0_first = ~i_role_host & reg_live[0] & (reg_cand != 6'd0);
  assign w_cand_nxt  = w_ep0_first ? 6'd0 : w_rr_nxt;

  // The candidate: it starts when its queue has the room for its next packet and, for a shared host
  // queue, when the queue is empty or already holds data of this channel (a periodic channel with
  // one transaction per microframe queues one packet at a time).
  assign w_c_host = ({26'd0, reg_cand} >= PARA_USB2_NEP1);
  assign w_c_idx  = w_c_host ? 4'(reg_cand - PARA_USB2_NEP1[5:0]) : reg_cand[3:0];
  assign w_c_ctrl = w_c_host ? i_hc_ctrl[w_c_idx] : i_epi_ctrl[w_c_idx];
  assign w_c_addr = w_c_host ? i_hc_dma[w_c_idx] : i_epi_dma[w_c_idx];
  assign w_c_per  = w_c_host & w_hc_per[w_c_idx];
  assign w_c_q    = w_c_host ? w_hc_q[w_c_idx] : ({1'b0, w_c_idx} + 5'd1);
  assign w_c_len  = (reg_rem[reg_cand] > {8'd0, w_c_ctrl[10:0]}) ? {1'b0, w_c_ctrl[10:0]} : reg_rem[reg_cand][11:0];
  assign w_c_rows = ({5'd0, w_c_len} + LPARA_BYTES[16:0] - 17'd1) >> LPARA_BSH;
  assign w_c_empty  = (reg_credit[w_c_q] == w_q_size[w_c_q]);
  assign w_c_own_ok = ~w_c_host | (PARA_USB2_HOST_CHQ_EN != 32'd0) | w_c_empty |
                      ((reg_own[w_c_per] == w_c_idx) & ~(w_c_per & (w_c_ctrl[28:27] != 2'd2) & (w_c_ctrl[28:27] != 2'd3)));

  // The candidate can send one packet now.
  assign w_c_ok   = reg_live[reg_cand] & w_role_msk[reg_cand] & ~w_cancel[reg_cand] &
                    ~(w_c_host ? w_c_ctrl[30] : w_c_ctrl[21]) & (reg_credit[w_c_q] >= w_c_rows) &
                    w_c_own_ok & ~reg_fl_wait[w_c_q];
  // A job starts only after the address write-back of the packet before has reached the CSR.
  assign w_pick   = (reg_fsm_tx_current_state == ENUM_ST_T_IDLE) & w_c_ok & i_dma_en & i_core_en & ~reg_halt &
                    ~i_soft_busy &
                    (reg_ld_epi_we == '0) & (reg_ld_hc_we == '0);

  // The running job was cancelled or armed again.
  assign w_t_abort = reg_t_abort | w_cancel[reg_t_slot] | w_arm[reg_t_slot];

  // Job table: live flag and remaining bytes of every slot.
  always_ff @(posedge i_clk_bus, negedge i_rst_n_bus) begin : p_ff_job
    if (!i_rst_n_bus) begin
      reg_en_i_d  <= '0;
      reg_en_h_d  <= '0;
      reg_dis_i_d <= '0;
      reg_dis_h_d <= '0;
      reg_live    <= '0;
      reg_rem     <= '0;
      reg_cand    <= 6'd0;
      reg_rr      <= 6'd0;
      reg_own     <= '0;
      reg_core_d  <= 1'b0;
    end else begin
      reg_core_d  <= i_core_en;
      for (int idx = 0; idx < PARA_USB2_NEP1; idx++) begin
        reg_en_i_d[idx]  <= i_epi_ctrl[idx][22];
        reg_dis_i_d[idx] <= i_epi_ctrl[idx][21];
      end
      for (int idx = 0; idx < PARA_USB2_NHC; idx++) begin
        reg_en_h_d[idx]  <= i_hc_ctrl[idx][31];
        reg_dis_h_d[idx] <= i_hc_ctrl[idx][30];
      end
      // End of the job: nothing left (a transmit descriptor with len = 0 clears the bytes left), a
      // window or configuration error, or the packet just written back.
      if ((reg_fsm_tx_current_state == ENUM_ST_T_CRED) & ~w_t_abort & ((reg_t_rem == 19'd0) | (w_t_win_hit & ~(w_sg & reg_t_dv))))
        reg_live[reg_t_slot] <= 1'b0;
      if (w_tx_upd & ~w_t_abort) begin
        if (reg_t_werr | (reg_t_rem <= {7'd0, reg_t_len})) begin
          reg_live[reg_t_slot] <= 1'b0;
          reg_rem[reg_t_slot]  <= 19'd0;
        end else begin
          reg_rem[reg_t_slot]  <= reg_t_rem - {7'd0, reg_t_len};
        end
      end
      for (int idx = 0; idx < LPARA_NS; idx++) begin
        if (w_cancel[idx])
          reg_live[idx] <= 1'b0;
        if (w_arm[idx])
          reg_live[idx] <= 1'b1;
      end
      for (int idx = 0; idx < PARA_USB2_NEP1; idx++) begin
        if (w_arm[idx])
          reg_rem[idx] <= i_epi_xfer[idx][18:0];
      end
      for (int idx = 0; idx < PARA_USB2_NHC; idx++) begin
        if (w_arm[PARA_USB2_NEP1 + idx])
          reg_rem[PARA_USB2_NEP1 + idx] <= i_hc_xfer[idx][18:0];
      end
      if (reg_fsm_tx_current_state == ENUM_ST_T_IDLE) begin
        if (!w_pick) begin
          reg_cand <= w_cand_nxt;
          if (!w_ep0_first)
            reg_rr <= w_rr_nxt;
        end
      end
      if (w_pick & w_c_host & (PARA_USB2_HOST_CHQ_EN == 32'd0))
        reg_own[w_c_per] <= w_c_idx;
    end
  end

  // Flush of a transmit queue. Software flush: the queue is blocked from the rising edge of fl_tx
  // and the flush is sent after fl_tx has fallen, so the register path of CLK-PHY was first. Host
  // channel that halted or that hardware disabled: the queue with its data is flushed. Fall of
  // core_en: every queue with data is flushed, also while the core stays disabled. A flush is sent
  // when no packet of its queue is in the fill; the FLUSHED event gives the credit back. A soft
  // reset empties the queues in CLK-PHY, so it drops the flush state.
  always_comb begin : p_com_fl
    w_fl_req   = '0;
    w_fl_ack   = '0;
    w_fl_rdy   = '0;
    for (int idx = 0; idx < PARA_USB2_NHC; idx++) begin
      if ((i_hc_halt_set[idx] | (reg_dis_h_d[idx] & ~i_hc_ctrl[idx][30])) & ~i_hc_ctrl[idx][15] &
          ((PARA_USB2_HOST_CHQ_EN != 32'd0) | (reg_own[w_hc_per[idx]] == idx[3:0])) &
          ((reg_credit[w_hc_q[idx]] != w_q_size[w_hc_q[idx]]) |
           ((reg_fsm_tx_current_state != ENUM_ST_T_IDLE) & (reg_t_q == w_hc_q[idx]))))
        w_fl_req[w_hc_q[idx]] = i_core_en & i_role_host;
    end
    for (int idx = 1; idx < LPARA_NQ; idx++) begin
      if (w_core_off & ((reg_credit[idx] != w_q_size[idx]) |
                        ((reg_fsm_tx_current_state != ENUM_ST_T_IDLE) & (reg_t_q == idx[4:0]))))
        w_fl_req[idx] = 1'b1;
    end
    for (int idx = LPARA_NQ - 1; idx >= 1; idx--) begin
      w_fl_ack[idx] = i_ev_vld & (i_ev_type == LPARA_EV_FLD[1:0]) & (i_ev_q == idx[4:0]);
      w_fl_rdy[idx] = reg_fl_send[idx] & ~reg_fl_out[idx] &
                      ((reg_fsm_tx_current_state == ENUM_ST_T_IDLE) | (reg_t_q != idx[4:0]));
    end
    w_fl_rdy[0] = reg_frx & (reg_fsm_rx_current_state == ENUM_ST_R_IDLE);
  end

  // Queue of the next flush command: the receive region first, then the lowest transmit queue.
  always_comb begin : p_com_fl_sel
    w_f_want = 1'b0;
    w_f_q    = 5'd0;
    for (int idx = LPARA_NQ - 1; idx >= 0; idx--) begin
      if (w_fl_rdy[idx]) begin
        w_f_want = 1'b1;
        w_f_q    = idx[4:0];
      end
    end
  end

  // Lowest queue whose flush can be sent now.
  always_comb begin : p_com_fl_gnt
    w_fl_gnt = '0;
    for (int idx = 1; idx < LPARA_NQ; idx++) begin
      w_fl_gnt[idx] = w_gnt_f & (w_f_q == idx[4:0]);
    end
  end

  // Flush of the receive region: the FIFO manager asks with a FLUSHED event of queue 0. The drain
  // starts no other packet, the queued events are dropped, and OP_FLUSH of queue 0 is the answer.
  assign w_frx_gnt = w_gnt_f & (w_f_q == 5'd0);

  // Receive flush request, kept until its OP_FLUSH is accepted.
  always_ff @(posedge i_clk_bus, negedge i_rst_n_bus) begin : p_ff_frx
    if (!i_rst_n_bus)
      reg_frx <= 1'b0;
    else if (i_soft_act | w_frx_gnt)
      reg_frx <= 1'b0;
    else if (i_ev_vld & (i_ev_type == LPARA_EV_FLD[1:0]) & (i_ev_q == 5'd0))
      reg_frx <= 1'b1;
  end

  // Ordered flush: block the queue, send OP_FLUSH, restore the credit on FLUSHED.
  always_ff @(posedge i_clk_bus, negedge i_rst_n_bus) begin : p_ff_fl
    if (!i_rst_n_bus) begin
      reg_fl_d     <= 1'b0;
      reg_fl_armed <= 1'b0;
      reg_fl_q     <= 5'd0;
      reg_fl_send  <= '0;
      reg_fl_out   <= '0;
      reg_fl_wait  <= '0;
    end else begin
      reg_fl_d <= i_fl_tx;
      if (i_soft_act) begin
        reg_fl_armed <= 1'b0;
        reg_fl_send  <= '0;
        reg_fl_out   <= '0;
        reg_fl_wait  <= '0;
      end else begin
        if (i_fl_tx & ~reg_fl_d & ({27'd0, i_tx_sel} < LPARA_NQ)) begin
          reg_fl_armed <= 1'b1;
          reg_fl_q     <= i_tx_sel;
        end else if (!i_fl_tx) begin
          reg_fl_armed <= 1'b0;
        end
        for (int idx = 1; idx < LPARA_NQ; idx++) begin
          if (w_fl_gnt[idx]) begin
            reg_fl_send[idx] <= 1'b0;
            reg_fl_out[idx]  <= 1'b1;
          end
          if (w_fl_req[idx] | (reg_fl_armed & ~i_fl_tx & (reg_fl_q == idx[4:0])))
            reg_fl_send[idx] <= 1'b1;
          if (w_fl_ack[idx]) begin
            reg_fl_out[idx]  <= 1'b0;
            reg_fl_wait[idx] <= reg_fl_send[idx] | (reg_fl_armed & (reg_fl_q == idx[4:0]));
          end
          if (w_fl_req[idx] | (i_fl_tx & ~reg_fl_d & (i_tx_sel == idx[4:0])))
            reg_fl_wait[idx] <= 1'b1;
        end
      end
    end
  end

  // Idle status: the receive side is idle when CLK-PHY holds no received data that was not
  // released and the drain is at rest; the transmit side when no packet is in the fill and no
  // armed job could start (a job that waits for room in its queue does not count).
  assign o_rx_idle = ~i_rx_pend & (reg_fsm_rx_current_state == ENUM_ST_R_IDLE) & (reg_evq_cnt == '0);
  assign o_tx_idle = (reg_fsm_tx_current_state == ENUM_ST_T_IDLE) &
                     (((reg_live & w_role_msk) == '0) | (reg_miss == LPARA_MISS_MAX[6:0]));

  // Event pulses when a direction goes from busy to idle.
  always_ff @(posedge i_clk_bus, negedge i_rst_n_bus) begin : p_ff_idle
    if (!i_rst_n_bus) begin
      reg_miss        <= 7'd0;
      reg_rx_idle_d   <= 1'b1;
      reg_tx_idle_d   <= 1'b1;
      reg_evt_rx_idle <= 1'b0;
      reg_evt_tx_idle <= 1'b0;
    end else begin
      if (w_pick | (w_arm != '0) | (reg_fsm_tx_current_state != ENUM_ST_T_IDLE))
        reg_miss <= 7'd0;
      else if (reg_miss != LPARA_MISS_MAX[6:0])
        reg_miss <= reg_miss + 7'd1;
      reg_rx_idle_d   <= o_rx_idle;
      reg_tx_idle_d   <= o_tx_idle;
      reg_evt_rx_idle <= o_rx_idle & ~reg_rx_idle_d;
      reg_evt_tx_idle <= o_tx_idle & ~reg_tx_idle_d;
    end
  end

  // Idle events toward the interrupt block.
  assign o_evt_rx_idle = reg_evt_rx_idle;
  assign o_evt_tx_idle = reg_evt_tx_idle;

  // Packet of the transmit fill: its length, rows and the burst limits.
  assign w_t_cap       = w_sg ? reg_t_dlen : reg_t_mps;
  assign w_t_len_calc  = (reg_t_rem > {8'd0, w_t_cap}) ? {1'b0, w_t_cap} : reg_t_rem[11:0];
  assign w_t_rbeat     = (reg_fsm_tx_current_state == ENUM_ST_T_R) & w_grant_t & i_axim_rvalid;
  assign w_t_rows_calc = ({5'd0, w_t_len_calc} + LPARA_BYTES[16:0] - 17'd1) >> LPARA_BSH;

  always_comb begin : p_com_tburst
    w_t_4k      = (w_t_4k_wide > 11'd16) ? 9'd16 : w_t_4k_wide[8:0];
    w_t_nb_calc = w_burst_r;
    if (reg_t_left < {8'd0, w_t_nb_calc})
      w_t_nb_calc = reg_t_left[8:0];
    if (w_t_4k < w_t_nb_calc)
      w_t_nb_calc = w_t_4k;
  end

  // AXI read channels follow the state of the transmit fill.
  assign o_axim_arid    = '0;
  assign o_axim_araddr  = w_dar ? w_dar64[PARA_USB2_AXI_ADDR_W-1:0] : reg_t_addr;
  assign o_axim_arlen   = w_dar ? LPARA_DESC_ARL[7:0] : (w_t_nb_calc[7:0] - 8'd1);
  assign o_axim_arsize  = LPARA_BSH[2:0];
  assign o_axim_arburst = 2'b01;
  assign o_axim_arcache = reg_ar_cfg[8:5];
  assign o_axim_arprot  = reg_ar_cfg[11:9];
  assign o_axim_arvalid = (reg_fsm_tx_current_state == ENUM_ST_T_AR) | w_dar;
  assign o_axim_rready  = ((reg_fsm_tx_current_state == ENUM_ST_T_R) & w_grant_t) | w_rx_dph_rd | w_tx_dph_rd;

  // Part 1, sequential: the state of the transmit fill.
  always_ff @(posedge i_clk_bus, negedge i_rst_n_bus) begin : p_ff_fsm_tx
    if (!i_rst_n_bus)
      reg_fsm_tx_current_state <= ENUM_ST_T_IDLE;
    else
      reg_fsm_tx_current_state <= w_fsm_tx_nxt_state;
  end

  // Part 2, combinational: next state of the transmit fill.
  always_comb begin : p_com_fsm_tx_nxt
    w_fsm_tx_nxt_state = reg_fsm_tx_current_state;
    case (reg_fsm_tx_current_state)
      ENUM_ST_T_IDLE: begin
        if (w_pick)
          w_fsm_tx_nxt_state = ENUM_ST_T_CRED;
      end
      ENUM_ST_T_CRED: begin
        // A window violation ends the job before any AXI access: a bad buffer of a descriptor is
        // written back with err, anything else goes back to idle.
        // A job that was ended leaves before it starts an AXI access of this packet.
        casez ({w_t_abort, w_t_win_hit, (w_sg & reg_t_dv), (reg_t_rem == 19'd0), (w_sg & ~reg_t_dv),
                (reg_credit[reg_t_q] >= w_t_rows_calc), w_rx_ar_busy})
          7'b1??????: w_fsm_tx_nxt_state = ENUM_ST_T_IDLE;
          7'b011????: w_fsm_tx_nxt_state = ENUM_ST_T_WBA;
          7'b010????: w_fsm_tx_nxt_state = ENUM_ST_T_IDLE;
          7'b00?1???: w_fsm_tx_nxt_state = ENUM_ST_T_IDLE;
          7'b00?01?0: w_fsm_tx_nxt_state = ENUM_ST_T_DAR;
          7'b00?0010: w_fsm_tx_nxt_state = ENUM_ST_T_AR;
          default:    w_fsm_tx_nxt_state = ENUM_ST_T_CRED;
        endcase
      end
      ENUM_ST_T_DAR: begin
        if (i_axim_arready)
          w_fsm_tx_nxt_state = ENUM_ST_T_DRD;
      end
      ENUM_ST_T_DRD: begin
        if (w_desc_last)
          w_fsm_tx_nxt_state = ENUM_ST_T_CRED;
      end
      ENUM_ST_T_WBA: begin
        if (i_axim_awready & ~w_rx_aw_busy)
          w_fsm_tx_nxt_state = ENUM_ST_T_WBW;
      end
      ENUM_ST_T_WBW: begin
        if (i_axim_wready)
          w_fsm_tx_nxt_state = ENUM_ST_T_WBB;
      end
      ENUM_ST_T_WBB: begin
        if (i_axim_bvalid)
          w_fsm_tx_nxt_state = ENUM_ST_T_UPD;
      end
      ENUM_ST_T_AR: begin
        if (i_axim_arready)
          w_fsm_tx_nxt_state = ENUM_ST_T_R;
      end
      ENUM_ST_T_R: begin
        if (o_axim_rready & i_axim_rvalid & i_axim_rlast)
          w_fsm_tx_nxt_state = (reg_t_left == 17'd1) ? ENUM_ST_T_CM : ENUM_ST_T_AR;
      end
      ENUM_ST_T_CM: begin
        if (w_grant_t)
          w_fsm_tx_nxt_state = (w_sg & ~w_t_abort) ? ENUM_ST_T_WBA : ENUM_ST_T_UPD;
      end
      ENUM_ST_T_UPD: begin
        if (!w_rx_upd)
          w_fsm_tx_nxt_state = ENUM_ST_T_IDLE;
      end
      default: w_fsm_tx_nxt_state = ENUM_ST_T_IDLE;
    endcase
  end

  // Transmit fill registers: the job of the packet in progress.
  always_ff @(posedge i_clk_bus, negedge i_rst_n_bus) begin : p_ff_tx
    if (!i_rst_n_bus) begin
      reg_t_slot <= 6'd0;
      reg_t_abort <= 1'b0;
      reg_t_host <= 1'b0;
      reg_t_idx  <= 5'd0;
      reg_t_q    <= 5'd0;
      reg_t_addr <= '0;
      reg_t_rem  <= 19'd0;
      reg_t_mps  <= 11'd0;
      reg_t_len  <= 12'd0;
      reg_t_rows <= 17'd0;
      reg_t_left <= 17'd0;
      reg_t_dp   <= 32'd0;
      reg_t_dv   <= 1'b0;
      reg_t_dlen <= 11'd0;
      reg_t_dctl <= 8'd0;
      reg_t_dorg <= 16'd0;
      reg_t_werr <= 1'b0;
      reg_t_derr <= 1'b0;
      reg_t_zlen <= 1'b0;
    end else begin
      if (w_pick) begin
        reg_t_abort <= 1'b0;
        reg_t_werr <= 1'b0;
        reg_t_derr <= 1'b0;
        reg_t_zlen <= 1'b0;
        reg_t_slot <= reg_cand;
        reg_t_host <= w_c_host;
        reg_t_idx  <= {1'b0, w_c_idx};
        reg_t_q    <= w_c_q;
        reg_t_addr <= w_t_base64[PARA_USB2_AXI_ADDR_W-1:0];
        reg_t_rem  <= reg_rem[reg_cand];
        reg_t_mps  <= w_c_ctrl[10:0];
        reg_t_dp   <= w_c_addr;
        reg_t_dv   <= 1'b0;
      end else if (reg_fsm_tx_current_state != ENUM_ST_T_IDLE) begin
        reg_t_abort <= w_t_abort;
      end
      if (reg_fsm_tx_current_state == ENUM_ST_T_CRED) begin
        reg_t_len  <= w_t_len_calc;
        reg_t_rows <= w_t_rows_calc;
        reg_t_left <= w_t_rows_calc;
      end
      // Window violation of the transmit fill: nothing is sent; a descriptor buffer keeps its
      // length (nothing transferred) and is written back with err, then the job ends.
      if (w_t_win_hit) begin
        reg_t_len  <= 12'd0;
        // No row is written, so T_UPD after the err write-back charges no credit (BUG-069, DEC-060).
        reg_t_rows <= 17'd0;
        reg_t_werr <= 1'b1;
        if (!(w_sg & reg_t_dv))
          reg_t_rem <= 19'd0;
      end
      if ((reg_fsm_tx_current_state == ENUM_ST_T_DRD) & w_desc_last & w_d_rerr)
        reg_t_derr <= 1'b1;
      if ((reg_fsm_tx_current_state == ENUM_ST_T_DRD) & w_desc_last & ~w_d_rerr) begin
        reg_t_addr <= w_d_addr64[PARA_USB2_AXI_ADDR_W-1:0];
        reg_t_dlen <= (w_d_w1[15:0] > {5'd0, reg_t_mps}) ? reg_t_mps : w_d_w1[10:0];
        reg_t_dctl <= w_d_w1[23:16];
        reg_t_dorg <= w_d_w1[15:0];
        reg_t_dv   <= 1'b1;
        // A descriptor of len 0 with bytes left is a descriptor error: the job ends through
        // w_t_win_hit in the next T_CRED, with an err write-back and dma_err (BUG-073, DEC-064).
        if (w_d_w1[15:0] == 16'd0)
          reg_t_zlen <= 1'b1;
      end
      if ((reg_fsm_tx_current_state == ENUM_ST_T_WBB) & i_axim_bvalid)
        reg_t_dp <= reg_t_dp + 32'd8;
      if ((reg_fsm_tx_current_state == ENUM_ST_T_UPD) & ~w_rx_upd)
        reg_t_dv <= 1'b0;
      if (w_t_rbeat) begin
        reg_t_left <= reg_t_left - 17'd1;
        reg_t_addr <= reg_t_addr + (PARA_USB2_AXI_ADDR_W)'(LPARA_BYTES);
      end
    end
  end

  // Bus port request arbitration: the transmit fill writes rows and commits, the receive drain
  // reads rows and releases packets; the two take turns when both ask. A flush goes when neither
  // asks. The commit carries the channel number as the owner of a host class queue.
  always_comb begin : p_com_rq
    w_r_want = 1'b0;
    w_r_op   = LPARA_OP_RD[2:0];
    w_t_want = 1'b0;
    w_t_op   = LPARA_OP_WR[2:0];
    if (reg_fsm_rx_current_state == ENUM_ST_R_POP) begin
      w_r_want = 1'b1;
      w_r_op   = LPARA_OP_POP[2:0];
    end else if ((reg_fsm_rx_current_state != ENUM_ST_R_IDLE) & ~w_rx_dph & (reg_r_rq_left != 17'd0) &
                 (reg_r_outst < LPARA_OUTST_MAX[2:0])) begin
      w_r_want = 1'b1;
    end
    if (reg_fsm_tx_current_state == ENUM_ST_T_CM) begin
      w_t_want = 1'b1;
      w_t_op   = LPARA_OP_COMMIT[2:0];
    end else if ((reg_fsm_tx_current_state == ENUM_ST_T_R) & i_axim_rvalid) begin
      w_t_want = 1'b1;
    end
  end

  assign w_sel_t   = w_t_want & (~w_r_want | reg_rq_pref);
  assign w_sel_r   = w_r_want & ~w_sel_t;
  assign w_grant_t = w_sel_t & i_rq_rdy;
  assign w_grant_r = w_sel_r & i_rq_rdy;
  assign w_sel_f   = w_f_want & ~w_t_want & ~w_r_want;
  assign w_gnt_f = w_sel_f & i_rq_rdy;
  assign o_rq_vld  = w_sel_t | w_sel_r | w_sel_f;
  assign o_rq_op   = w_sel_f ? LPARA_OP_FLUSH[2:0] : (w_sel_t ? w_t_op : w_r_op);
  assign o_rq_q    = w_sel_f ? w_f_q : (w_sel_t ? reg_t_q : reg_r_tag);
  assign o_rq_data = (w_sel_t & (reg_fsm_tx_current_state == ENUM_ST_T_CM)) ?
                     (LPARA_ROW_W)'(reg_t_idx[3:0]) : i_axim_rdata;

  always_ff @(posedge i_clk_bus, negedge i_rst_n_bus) begin : p_ff_pref
    if (!i_rst_n_bus)
      reg_rq_pref <= 1'b0;
    else if (w_grant_t)
      reg_rq_pref <= 1'b0;
    else if (w_grant_r)
      reg_rq_pref <= 1'b1;
  end

  // Buffer address updates: the receive drain has priority; the new address is the old address
  // moved by the padded size of the packet.
  assign w_rx_upd     = (reg_fsm_rx_current_state == ENUM_ST_R_UPD);
  assign w_tx_upd     = (reg_fsm_tx_current_state == ENUM_ST_T_UPD) & ~w_rx_upd;
  assign w_r_addr_nxt = reg_r_addr;
  assign w_t_addr_nxt = reg_t_addr;

  always_ff @(posedge i_clk_bus, negedge i_rst_n_bus) begin : p_ff_ld
    if (!i_rst_n_bus) begin
      reg_ld_addr   <= 32'd0;
      reg_ld_epi_we <= '0;
      reg_ld_epo_we <= '0;
      reg_ld_hc_we  <= '0;
    end else begin
      reg_ld_epi_we <= '0;
      reg_ld_epo_we <= '0;
      reg_ld_hc_we  <= '0;
      if (w_rx_upd) begin
        reg_ld_addr <= w_sg ? reg_r_dp : w_r_addr_nxt[31:0];
        if (i_role_host)
          reg_ld_hc_we[reg_r_tag[3:0]] <= 1'b1;
        else
          reg_ld_epo_we[reg_r_tag[3:0]] <= 1'b1;
      end else if (w_tx_upd & ~w_t_abort) begin
        reg_ld_addr <= w_sg ? reg_t_dp : w_t_addr_nxt[31:0];
        if (reg_t_host)
          reg_ld_hc_we[reg_t_idx[3:0]] <= 1'b1;
        else
          reg_ld_epi_we[reg_t_idx[3:0]] <= 1'b1;
      end
    end
  end

  assign o_ld_addr   = reg_ld_addr;
  assign o_ld_epi_we = reg_ld_epi_we;
  assign o_ld_epo_we = reg_ld_epo_we;
  assign o_ld_hc_we  = reg_ld_hc_we;

  // Errors: a non-OKAY write response or read beat is an AXI error and stops the engine through
  // the interrupt (the error is reported once per response).
  always_ff @(posedge i_clk_bus, negedge i_rst_n_bus) begin : p_ff_err
    if (!i_rst_n_bus) begin
      reg_axi_err <= 1'b0;
      reg_dma_err <= 1'b0;
      reg_win_err <= 1'b0;
      reg_halt    <= 1'b0;
    end else begin
      reg_axi_err <= (i_axim_bvalid & o_axim_bready & (i_axim_bresp != 2'b00)) |
                     (i_axim_rvalid & o_axim_rready & (i_axim_rresp != 2'b00));
      // Window violation, misalignment or tag out of range of the receive drain (packet dropped at the
      // pick; in scatter-gather mode also a zero-length packet, BUG-072), or
      // window violation or maximum packet size 0 of the transmit fill (w_t_win_hit, BUG-066).
      reg_win_err <= ((reg_fsm_rx_current_state == ENUM_ST_R_IDLE) & w_rx_go & ((w_r_rows_head != 17'd0) | w_sg) &
                      w_r_bad) | w_t_win_hit;
      reg_dma_err <= reg_axi_err | reg_win_err |
                     ((reg_fsm_rx_current_state == ENUM_ST_R_DRD) & w_desc_last & w_d_rx_bad);
      // With ahb_err_stop = 1 an AXI error stops the DMA: no new packet is started until software
      // clears dma_en (ERR-007, BUG-009). The packet in progress is finished.
      if (!i_dma_en)
        reg_halt <= 1'b0;
      else if (reg_axi_err & i_err_stop)
        reg_halt <= 1'b1;
    end
  end

  assign o_axi_err = reg_axi_err;
  assign o_dma_err = reg_dma_err;

endmodule
