`timescale 1ns/1ns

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
