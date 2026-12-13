module testbench;
  reg clk;
  reg rst_n;
  reg start;
  reg [15:0] ain;
  reg [15:0] bin;
  wire [31:0] yout;
  wire done;

  integer i;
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
    rst_n = 1;
    start = 0;

    // Standard TB resets the DUT before every test vector
    for (i = 0; i < 100; i = i + 1) begin
      rst_n = 0;
      #100;
      rst_n = 1;
      #50;
      ain = $random;
      bin = $random;
      #50;
      start = 1;
      
      while (done !== 1) begin
        #10;
      end
      
      expected_product = ain * bin;
      if (yout !== expected_product) begin
        fail_count = fail_count + 1;
      end
      
      start = 0;
      #100;
    end

    if (fail_count == 0)
      $display("=========== STANDARD TB: Design Passed (Bug Masked) ===========");
    else
      $display("=========== STANDARD TB: Failed with %d failures ===========", fail_count);
      
    $finish;
  end
endmodule
