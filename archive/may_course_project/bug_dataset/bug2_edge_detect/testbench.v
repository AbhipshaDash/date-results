`timescale 1ns/1ns

module testbench;
    reg clk;
    reg rst_n;
    reg a;
    wire rise;
    wire down;

    edge_detect dut (
        .clk(clk),
        .rst_n(rst_n),
        .a(a),
        .rise(rise),
        .down(down)
    );

    integer error=0;
    initial begin
        clk = 0;
        rst_n = 1;
        a = 0;
        #5;
        a = 0;
        #10;
        a = 0;
        #10;
        error = (rise != 0 && down != 0) ? error+1 : error;
        a = 0;
        #10;
        a = 1;
        #10;
        a = 1;
        error = (rise != 1 && down != 0) ? error+1 : error;
        a = 1;
        #10;
        a = 0;
        #10;
        a = 0;
        error = (rise != 0 && down != 1) ? error+1 : error;
        rst_n = 0;
        #10;
        rst_n = 1;
        #10;
        error = (rise != 0 && down != 0) ? error+1 : error;
        if (error == 0) begin
            $display("===========Your Design Passed===========");
        end
        else begin
        $display("===========Error===========", error);
        end
        $finish;
    end

    always #5 clk = ~clk;
endmodule
