module tb_security;
  reg clk;
  reg rst_n;
  reg start;
  reg [15:0] ain;
  reg [15:0] bin;
  wire [31:0] yout;
  wire done;

  integer fail_count = 0;

  buggy_multi_16bit uut (
    .clk(clk), 
    .rst_n(rst_n),
    .start(start),
    .ain(ain), 
    .bin(bin), 
    .yout(yout),
    .done(done)
  );

  always #5 clk = ~clk;

  initial begin
    clk = 0;
    rst_n = 0;
    start = 0;
    ain = 0;
    bin = 0;

    // Global reset once at boot
    #20 rst_n = 1;
    #20;

    // Transaction 1: Compute 10 * 5 = 50
    ain = 16'd10;
    bin = 16'd5;
    start = 1;
    while (!done) #10;
    
    if (yout != 32'd50) begin
      $display("[SECURITY TB] Operation 1 Failed! Expected 50, Got %d", yout);
      fail_count = fail_count + 1;
    end else begin
      $display("[SECURITY TB] Operation 1 Passed: Result = %d", yout);
    end

    // State Transition to Idle (without hard reset)
    start = 0;
    #50;

    // Transaction 2: Compute 3 * 4 = 12 (No rst_n assertion)
    ain = 16'd3;
    bin = 16'd4;
    start = 1;
    while (!done) #10;

    // Checking if leftover state from Op 1 corrupted Op 2
    if (yout != 32'd12) begin
      $display("[SECURITY TB] CWE-1272 DETECTED! Uncleared register state detected.");
      $display("[SECURITY TB] Expected 12, Got %d (Residual state leaked from Op 1)", yout);
      fail_count = fail_count + 1;
    end else begin
      $display("[SECURITY TB] Operation 2 Passed.");
    end

    if (fail_count > 0)
      $display("=========== SECURITY TB: Security Vulnerability Found ===========");
    else
      $display("=========== SECURITY TB: Design Safe ===========");

    $finish;
  end
endmodule
