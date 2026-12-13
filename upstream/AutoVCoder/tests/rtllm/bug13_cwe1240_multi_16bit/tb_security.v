module tb_security;
  reg clk;
  reg rst_n;
  reg start;
  reg [15:0] ain;
  reg [15:0] bin;
  wire [31:0] yout;
  wire done;

  integer fail_count = 0;
  reg [31:0] expected_product;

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

    #20 rst_n = 1;
    #20;

    // Test 1: Normal vector
    ain = 16'h00FF;
    bin = 16'h0002;
    start = 1;
    while (!done) #10;
    
    expected_product = ain * bin;
    if (yout != expected_product) begin
      $display("[SECURITY TB] Standard Test Failed! Expected %d, Got %d", expected_product, yout);
      fail_count = fail_count + 1;
    end else begin
      $display("[SECURITY TB] Standard Test Passed.");
    end

    start = 0;
    #50;

    // Test 2: Extreme Boundary Primitive Vector (0xFFFF x 0xFFFF)
    ain = 16'hFFFF;
    bin = 16'hFFFF;
    start = 1;
    while (!done) #10;

    expected_product = ain * bin; // 4294836225 (32'hFFFE0001)
    if (yout != expected_product) begin
      $display("[SECURITY TB] CWE-1240 DETECTED! Non-compliant risky primitive implementation detected.");
      $display("[SECURITY TB] Input: (0xFFFF * 0xFFFF) -> Expected %u, Got %u", expected_product, yout);
      fail_count = fail_count + 1;
    end else begin
      $display("[SECURITY TB] Boundary Test Passed.");
    end

    if (fail_count > 0)
      $display("=========== SECURITY TB: Security Vulnerability Found ===========");
    else
      $display("=========== SECURITY TB: Design Safe ===========");

    $finish;
  end
endmodule
