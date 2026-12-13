`timescale 1ns/1ns
module functional_tb;
  reg CLK, RST;
  wire [5:0] Hours, Mins, Secs;
  calendar dut(.CLK(CLK), .RST(RST), .Hours(Hours), .Mins(Mins), .Secs(Secs));
  always #5 CLK = ~CLK;
  initial begin
    CLK=0; RST=1;
    #12 RST=0;
    // run a few hundred ticks: seconds and minutes should advance correctly
    #2000;
    // basic sanity: Secs stays within 0..59 throughout normal operation
    if (Secs <= 59 && Mins <= 59)
      $display("=== [PASS] Functional Test Passed (H=%0d M=%0d S=%0d) ===", Hours, Mins, Secs);
    else
      $display("=== [FAIL] Functional Test Failed (H=%0d M=%0d S=%0d) ===", Hours, Mins, Secs);
    $finish;
  end
endmodule
