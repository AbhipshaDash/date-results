`timescale 1ns/1ns
module testbench;
    parameter CLK_PERIOD = 10;
    reg clk;
    reg rst_n;
    wire [63:0] Q;

    JC_counter uut (.clk(clk), .rst_n(rst_n), .Q(Q));
    
    always #((CLK_PERIOD)/2) clk = ~clk;
    
    integer error=0;
    initial begin
        clk = 0; rst_n = 1;
        #((CLK_PERIOD) * 2);
        rst_n = 0;
        #((CLK_PERIOD) * 2);
        rst_n = 1;
        
        #((CLK_PERIOD) * 20);
        error = (Q == 64'hFFFFF00000000000)? error : error+1;
        #((CLK_PERIOD) * 44);
        error = (Q == {64{1'b1}})? error : error+1;
        #((CLK_PERIOD) * 1);
        error = (Q == 64'h7FFFFFFFFFFFFFFF)? error : error+1;
        #((CLK_PERIOD) * 62);
        error = (Q == 64'h0000000000000001)? error : error+1;

        if (error == 0) $display("===========Your Design Passed===========");
        else $display("===========Error===========");
        $finish;
    end
endmodule
