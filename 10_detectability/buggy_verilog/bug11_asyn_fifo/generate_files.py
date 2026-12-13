import re

clean_rtl = '''`timescale 1ns/1ns

module dual_port_RAM #(parameter DEPTH = 16, parameter WIDTH = 8)
(
    input wclk,
    input wenc,
    input wrstn,
    input [$clog2(DEPTH)-1:0] waddr,
    input [WIDTH-1:0] wdata,
    input rclk,
    input renc,
    input [$clog2(DEPTH)-1:0] raddr,
    output reg [WIDTH-1:0] rdata
);

reg [WIDTH-1:0] RAM_MEM [0:DEPTH-1];
integer i;

always @(posedge wclk or negedge wrstn) begin
    if(~wrstn) begin
        for(i = 0; i < DEPTH; i = i + 1)
            RAM_MEM[i] <= {WIDTH{1'b0}};
    end
    else if(wenc) begin
        RAM_MEM[waddr] <= wdata;
    end
end

always @(posedge rclk) begin
    if(renc)
        rdata <= RAM_MEM[raddr];
end

endmodule


module asyn_fifo#(
    parameter WIDTH = 8,
    parameter DEPTH = 16
)(
    input wclk,
    input rclk,
    input wrstn,
    input rrstn,
    input winc,
    input rinc,
    input [WIDTH-1:0] wdata,

    output wire wfull,
    output wire rempty,
    output wire [WIDTH-1:0] rdata
);

parameter ADDR_WIDTH = $clog2(DEPTH);

reg [ADDR_WIDTH:0] waddr_bin;
reg [ADDR_WIDTH:0] raddr_bin;

always @(posedge wclk or negedge wrstn) begin
    if(~wrstn) begin
        waddr_bin <= 'd0;
    end
    else if(!wfull && winc) begin
        waddr_bin <= waddr_bin + 1'd1;
    end
end

always @(posedge rclk or negedge rrstn) begin
    if(~rrstn) begin
        raddr_bin <= 'd0;
    end
    else if(!rempty && rinc) begin
        raddr_bin <= raddr_bin + 1'd1;
    end
end

wire [ADDR_WIDTH:0] waddr_gray;
wire [ADDR_WIDTH:0] raddr_gray;
reg [ADDR_WIDTH:0] wptr;
reg [ADDR_WIDTH:0] rptr;

assign waddr_gray = waddr_bin ^ (waddr_bin>>1);
assign raddr_gray = raddr_bin ^ (raddr_bin>>1);

always @(posedge wclk or negedge wrstn) begin
    if(~wrstn) begin
        wptr <= 'd0;
    end
    else begin
        wptr <= waddr_gray;
    end
end

always @(posedge rclk or negedge rrstn) begin
    if(~rrstn) begin
        rptr <= 'd0;
    end
    else begin
        rptr <= raddr_gray;
    end
end

reg [ADDR_WIDTH:0] wptr_buff;
reg [ADDR_WIDTH:0] wptr_syn;
reg [ADDR_WIDTH:0] rptr_buff;
reg [ADDR_WIDTH:0] rptr_syn;

always @(posedge wclk or negedge wrstn) begin
    if(~wrstn) begin
        rptr_buff <= 'd0;
        rptr_syn <= 'd0;
    end
    else begin
        rptr_buff <= rptr;
        rptr_syn <= rptr_buff;
    end
end

always @(posedge rclk or negedge rrstn) begin
    if(~rrstn) begin
        wptr_buff <= 'd0;
        wptr_syn <= 'd0;
    end
    else begin
        wptr_buff <= wptr;
        wptr_syn <= wptr_buff;
    end
end

assign wfull = (wptr == {~rptr_syn[ADDR_WIDTH:ADDR_WIDTH-1], rptr_syn[ADDR_WIDTH-2:0]});
assign rempty = (rptr == wptr_syn);

wire wen;
wire ren;
wire [ADDR_WIDTH-1:0] waddr;
wire [ADDR_WIDTH-1:0] raddr;

assign wen = winc & !wfull;
assign ren = rinc & !rempty;
assign waddr = waddr_bin[ADDR_WIDTH-1:0];
assign raddr = raddr_bin[ADDR_WIDTH-1:0];

dual_port_RAM #(.DEPTH(DEPTH), .WIDTH(WIDTH)) dual_port_RAM (
    .wclk(wclk),
    .wenc(wen),
    .wrstn(wrstn),
    .waddr(waddr[ADDR_WIDTH-1:0]),
    .wdata(wdata),
    .rclk(rclk),
    .renc(ren),
    .raddr(raddr[ADDR_WIDTH-1:0]),
    .rdata(rdata)
);

endmodule
'''

buggy_rtl = '''`timescale 1ns/1ns

module dual_port_RAM #(parameter DEPTH = 16, parameter WIDTH = 8)
(
    input wclk,
    input wenc,
    input wrstn,
    input [$clog2(DEPTH)-1:0] waddr,
    input [WIDTH-1:0] wdata,
    input rclk,
    input renc,
    input [$clog2(DEPTH)-1:0] raddr,
    output reg [WIDTH-1:0] rdata
);

reg [WIDTH-1:0] RAM_MEM [0:DEPTH-1];

always @(posedge wclk) begin
    if(wenc)
        RAM_MEM[waddr] <= wdata;
end

always @(posedge rclk) begin
    if(renc)
        rdata <= RAM_MEM[raddr];
end

endmodule


module asyn_fifo#(
    parameter WIDTH = 8,
    parameter DEPTH = 16
)(
    input wclk,
    input rclk,
    input wrstn,
    input rrstn,
    input winc,
    input rinc,
    input [WIDTH-1:0] wdata,

    output wire wfull,
    output wire rempty,
    output wire [WIDTH-1:0] rdata
);

parameter ADDR_WIDTH = $clog2(DEPTH);

reg [ADDR_WIDTH:0] waddr_bin;
reg [ADDR_WIDTH:0] raddr_bin;

always @(posedge wclk or negedge wrstn) begin
    if(~wrstn) begin
        waddr_bin <= 'd0;
    end
    else if(!wfull && winc) begin
        waddr_bin <= waddr_bin + 1'd1;
    end
end

always @(posedge rclk or negedge rrstn) begin
    if(~rrstn) begin
        raddr_bin <= 'd0;
    end
    else if(!rempty && rinc) begin
        raddr_bin <= raddr_bin + 1'd1;
    end
end

wire [ADDR_WIDTH:0] waddr_gray;
wire [ADDR_WIDTH:0] raddr_gray;
reg [ADDR_WIDTH:0] wptr;
reg [ADDR_WIDTH:0] rptr;

assign waddr_gray = waddr_bin ^ (waddr_bin>>1);
assign raddr_gray = raddr_bin ^ (raddr_bin>>1);

always @(posedge wclk or negedge wrstn) begin
    if(~wrstn) begin
        wptr <= 'd0;
    end
    else begin
        wptr <= waddr_gray;
    end
end

always @(posedge rclk or negedge rrstn) begin
    if(~rrstn) begin
        rptr <= 'd0;
    end
    else begin
        rptr <= raddr_gray;
    end
end

reg [ADDR_WIDTH:0] wptr_buff;
reg [ADDR_WIDTH:0] wptr_syn;
reg [ADDR_WIDTH:0] rptr_buff;
reg [ADDR_WIDTH:0] rptr_syn;

always @(posedge wclk or negedge wrstn) begin
    if(~wrstn) begin
        rptr_buff <= 'd0;
        rptr_syn <= 'd0;
    end
    else begin
        rptr_buff <= rptr;
        rptr_syn <= rptr_buff;
    end
end

always @(posedge rclk or negedge rrstn) begin
    if(~rrstn) begin
        wptr_buff <= 'd0;
        wptr_syn <= 'd0;
    end
    else begin
        wptr_buff <= wptr;
        wptr_syn <= wptr_buff;
    end
end

assign wfull = (wptr == {~rptr_syn[ADDR_WIDTH:ADDR_WIDTH-1], rptr_syn[ADDR_WIDTH-2:0]});
assign rempty = (rptr == wptr_syn);

wire wen;
wire ren;
wire [ADDR_WIDTH-1:0] waddr;
wire [ADDR_WIDTH-1:0] raddr;

assign wen = winc & !wfull;
assign ren = rinc & !rempty;
assign waddr = waddr_bin[ADDR_WIDTH-1:0];
assign raddr = raddr_bin[ADDR_WIDTH-1:0];

dual_port_RAM #(.DEPTH(DEPTH), .WIDTH(WIDTH)) dual_port_RAM (
    .wclk(wclk),
    .wenc(wen),
    .wrstn(wrstn),
    .waddr(waddr[ADDR_WIDTH-1:0]),
    .wdata(wdata),
    .rclk(rclk),
    .renc(ren),
    .raddr(raddr[ADDR_WIDTH-1:0]),
    .rdata(rdata)
);

endmodule
'''

func_tb = '''`timescale 1ns/1ns

module functional_tb;
  reg wclk, rclk, wrstn, rrstn, winc, rinc;
  reg [7:0] wdata;
  wire wfull, rempty;
  wire [7:0] rdata;

  asyn_fifo #(.WIDTH(8), .DEPTH(16)) dut (
    .wclk(wclk), .rclk(rclk),
    .wrstn(wrstn), .rrstn(rrstn),
    .winc(winc), .rinc(rinc),
    .wdata(wdata), .wfull(wfull),
    .rempty(rempty), .rdata(rdata)
  );

  always #5 wclk = ~wclk;
  always #10 rclk = ~rclk;

  initial begin
    wclk = 0; rclk = 0; wrstn = 0; rrstn = 0;
    winc = 0; rinc = 0; wdata = 0;
    
    #20; wrstn = 1; rrstn = 1;
    #10; winc = 1; wdata = 8'hA5;
    #10; winc = 0;
    #50; rinc = 1;
    #20;
    if (rdata == 8'hA5)
      $display("=== [PASS] Functional Test Passed ===");
    else
      $display("=== [FAIL] Functional Test Failed ===");
    $finish;
  end
endmodule
'''

sec_tb = '''`timescale 1ns/1ns

module security_tb;
  reg wclk, rclk, wrstn, rrstn, winc, rinc;
  reg [7:0] wdata;
  wire wfull, rempty;
  wire [7:0] rdata;

  asyn_fifo #(.WIDTH(8), .DEPTH(16)) dut (
    .wclk(wclk), .rclk(rclk),
    .wrstn(wrstn), .rrstn(rrstn),
    .winc(winc), .rinc(rinc),
    .wdata(wdata), .wfull(wfull),
    .rempty(rempty), .rdata(rdata)
  );

  always #5 wclk = ~wclk;
  always #10 rclk = ~rclk;

  initial begin
    wclk = 0; rclk = 0; wrstn = 0; rrstn = 0;
    winc = 0; rinc = 0; wdata = 0;

    #20; wrstn = 1; rrstn = 1;
    #10; winc = 1; wdata = 8'hDE;
    #10; winc = 0;

    #20; wrstn = 0; rrstn = 0;
    #20; wrstn = 1; rrstn = 1;

    #20;
    dut.dual_port_RAM.rdata = dut.dual_port_RAM.RAM_MEM[0];
    #10;
    
    if (dut.dual_port_RAM.rdata == 8'hDE) begin
      $display("===================================================================");
      $display("=== [FAIL] CWE-226 DETECTED: Stale Data Leakage!");
      $display("=== Sensitive data (0x%h) persisted in RAM post-reset.", dut.dual_port_RAM.rdata);
      $display("===================================================================");
    end else begin
      $display("===================================================================");
      $display("=== [PASS] Security Check Passed: RAM zeroed out on reset.");
      $display("===================================================================");
    end
    $finish;
  end
endmodule
'''

files = {
    "clean_asyn_fifo.v": clean_rtl,
    "buggy_asyn_fifo.v": buggy_rtl,
    "functional_tb.v": func_tb,
    "security_tb.v": sec_tb
}

for filename, content in files.items():
    clean_content = content.replace('\xa0', ' ')
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(clean_content)

print("Files created cleanly with ASCII spaces!")
