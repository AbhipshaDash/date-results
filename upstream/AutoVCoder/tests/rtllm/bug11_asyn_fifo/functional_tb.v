`timescale 1ns/1ns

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
