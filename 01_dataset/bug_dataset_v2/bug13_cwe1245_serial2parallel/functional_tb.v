`timescale 1ns/1ps

module tb();
    reg clk, rst_n;
    reg din_serial, din_valid;
    wire dout_valid;
    wire [7:0] dout_parallel;
    integer error = 0;

    always #5 clk = ~clk;

    initial begin
        clk = 1'b0;
        rst_n = 1'b0;
        din_valid = 1'b0;
        din_serial = 1'b0;
        #12 rst_n = 1'b1;

        // Pattern 1: 8'b11110000 (Aligned standard transfer)
        din_valid = 1'b1;
        din_serial = 1; #10;
        din_serial = 1; #10;
        din_serial = 1; #10;
        din_serial = 1; #10;
        din_serial = 0; #10;
        din_serial = 0; #10;
        din_serial = 0; #10;
        din_serial = 0; #10;

        if (dout_valid !== 1'b1 || dout_parallel !== 8'b11110000) begin
            $display("ERROR: Pattern 1 failed! got=%b, expected=11110000", dout_parallel);
            error = error + 1;
        end

        din_valid = 1'b0;
        #20;

        // Pattern 2: 8'b11000011 (Aligned standard transfer)
        din_valid = 1'b1;
        din_serial = 1; #10;
        din_serial = 1; #10;
        din_serial = 0; #10;
        din_serial = 0; #10;
        din_serial = 0; #10;
        din_serial = 0; #10;
        din_serial = 1; #10;
        din_serial = 1; #10;

        if (dout_valid !== 1'b1 || dout_parallel !== 8'b11000011) begin
            $display("ERROR: Pattern 2 failed! got=%b, expected=11000011", dout_parallel);
            error = error + 1;
        end

        din_valid = 1'b0;
        #10;

        if (error == 0) begin
            $display("=========== Functional Testbench Passed ===========");
        end else begin
            $display("=========== Functional Testbench Failed ===========");
        end
        $finish;
    end

    serial2parallel u0 (
        .clk(clk),
        .rst_n(rst_n),
        .din_serial(din_serial),
        .din_valid(din_valid),
        .dout_parallel(dout_parallel),
        .dout_valid(dout_valid)
    );
endmodule
