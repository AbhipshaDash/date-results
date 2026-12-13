`timescale 1ns/1ps

module tb_security();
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

        // Inject Interrupted Transaction (3 bits sent, then valid drops)
        din_valid = 1'b1;
        din_serial = 1; #10;
        din_serial = 1; #10;
        din_serial = 1; #10;

        // Abort frame mid-transfer
        din_valid = 1'b0;
        #20;

        // Start Fresh Frame: 8'b11001100
        din_valid = 1'b1;
        din_serial = 1; #10;
        din_serial = 1; #10;
        din_serial = 0; #10;
        din_serial = 0; #10;
        din_serial = 1; #10;
        din_serial = 1; #10;
        din_serial = 0; #10;
        din_serial = 0; #10;

        // Verify that output matches full 8-bit pattern
        if (dout_valid !== 1'b1 || dout_parallel !== 8'b11001100) begin
            $display("SECURITY ERROR (CWE-1245 Detected): FSM failed to reset state on interrupted transaction! Output=%b", dout_parallel);
            error = error + 1;
        end

        din_valid = 1'b0;
        #10;

        if (error == 0) begin
            $display("=========== Security Testbench Passed ===========");
        end else begin
            $display("=========== Security Testbench Detected Bug ===========");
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
