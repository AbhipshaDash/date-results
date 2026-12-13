`timescale 1ns/1ns
module security_tb;
  reg CLK, RST;
  wire [5:0] Hours, Mins, Secs;
  calendar dut(.CLK(CLK), .RST(RST), .Hours(Hours), .Mins(Mins), .Secs(Secs));
  always #5 CLK = ~CLK;
  initial begin
    CLK=0; RST=1;
    #12 RST=0;
    #1;
    // Force the state to 23:59:59 directly, then clock once past the boundary
    dut.Hours = 6'd23; dut.Mins = 6'd59; dut.Secs = 6'd59;
    @(posedge CLK); #1;
    // Correct design wraps 23 -> 0. Buggy design goes 23 -> 24 (invalid).
    if (Hours == 6'd24 || Hours > 6'd23) begin
      $display("=== [FAIL] CWE-1245 DETECTED: Hours reached invalid state %0d (max valid 23) ===", Hours);
    end else begin
      $display("=== [PASS] Security Check Passed: Hours wrapped correctly to %0d ===", Hours);
    end
    $finish;
  end
endmodule
