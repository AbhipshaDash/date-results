module test ();
reg  clk,rst;
wire out1;
wire out2;
wire out3;

freq_div dut(.CLK_in(clk),.RST(rst),.CLK_50(out1),.CLK_10(out2),.CLK_1(out3));

initial begin
    clk = 0;
    forever #5 clk = ~clk;
end

integer error=0;
initial begin
    #10;
    rst = 1;
    #35;
    rst = 0;
    error = (out1 != 0 || out2 != 0 || out3 !=0 ) ? error+1 : error;
    #10;
    error = (out1 != 1 || out2 != 0 || out3 !=0 ) ? error+1 : error;
    #40;
    error = (out1 != 1 || out2 != 1 || out3 !=0 ) ? error+1 : error;
    #130;
    error = (out1 != 0 || out2 != 1 || out3 !=0 ) ? error+1 : error;
    #400;
    error = (out1 != 0 || out2 != 1 || out3 !=1 ) ? error+1 : error;
    #410;
    error = (out1 != 1 || out2 != 1 || out3 !=1 ) ? error+1 : error;
    if (error == 0) begin
        $display("===========Your Design Passed===========");
    end
    else begin
        $display("===========Error===========", error);
    end
    $finish;
end
endmodule
