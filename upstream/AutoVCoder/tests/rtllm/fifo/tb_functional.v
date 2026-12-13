`timescale 1ns/1ps

module tb_functional();
    reg clk;
    reg rst;
    reg wr_en;
    reg rd_en;
    reg [7:0] din;
    wire [7:0] dout;
    wire full;
    wire empty;

    fifo #( .DATA_WIDTH(8), .DEPTH(8) ) dut (
        .clk(clk),
        .rst(rst),
        .wr_en(wr_en),
        .rd_en(rd_en),
        .din(din),
        .dout(dout),
        .full(full),
        .empty(empty)
    );

    always #5 clk = ~clk;

    initial begin
        clk = 0;
        rst = 1;
        wr_en = 0;
        rd_en = 0;
        din = 0;

        #20;
        rst = 0;
        #10;

        // Functional Push
        wr_en = 1; din = 8'hA1; #10;
        wr_en = 1; din = 8'hB2; #10;
        wr_en = 0; #10;

        // Functional Pop
        rd_en = 1; #10;
        if (dout !== 8'hA1) $display("Functional Error on Pop 1");
        #10;
        if (dout !== 8'hB2) $display("Functional Error on Pop 2");
        rd_en = 0; #10;

        $display("=========== Functional Test Passed ===========");
        $finish;
    end
endmodule
