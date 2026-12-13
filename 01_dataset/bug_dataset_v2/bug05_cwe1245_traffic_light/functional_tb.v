`timescale 1ns/1ns
module tb_traffic_light;
  reg clk, rst_n, pass_request;
  wire [7:0] clock;
  wire red, yellow, green;
  
  traffic_light uut (.clk(clk), .rst_n(rst_n), .pass_request(pass_request), .clock(clock), .red(red), .yellow(yellow), .green(green));
  
  always #5 clk = ~clk;

  integer error = 0;
  initial begin
    clk = 0; rst_n = 0; pass_request = 0;
    #10 rst_n = 1;
    #30;
    if (!(red==1 && yellow==0 && green==0)) error = error + 1;
    #100;
    if (!(red==0 && yellow==0 && green==1)) error = error + 1;
    #600;
    if (!(red==0 && yellow==1 && green==0)) error = error + 1;
    #150;
    pass_request = 1;
    #10;
    if (error == 0) $display("===========Your Design Passed===========");
    else $display("===========Failed===========", error);
    $finish;
  end
endmodule
