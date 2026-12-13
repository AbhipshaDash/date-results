`timescale 1ns/1ps
module accu_exploit_tb;
    reg clk=0, rst_n=0, valid_in=0;
    reg [7:0] data_in=0;
    wire valid_out;
    wire [9:0] data_out;

    accu uut (clk, rst_n, data_in, valid_in, valid_out, data_out);
    initial forever #5 clk=~clk;

    initial begin
        // Session 1: Secret calculation (e.g., 50 + 50)
        #10 rst_n = 1;
        @(posedge clk); valid_in = 1; data_in = 8'd50;
        @(posedge clk); data_in = 8'd50;
        @(posedge clk); valid_in = 0;
        #1; $display("Mid-Session Sum: %d", uut.data_out);
        
        // ATTACK: Trigger reset mid-operation
        $display("--- Triggering Reset ---");
        rst_n = 0; #20 rst_n = 1;
        #1;
        $display("Post-Reset Sum register: %d", uut.data_out);

        if (uut.data_out !== 0) begin
            $display("EXPLOIT DETECTED: CWE-1272! Residual data '100' leaked across reset.");
            $display("===========EXPLOIT DETECTED===========");
        end else begin
            $display("SUCCESS: Accumulator cleared.");
            $display("===========Your Design Passed===========");
        end
        $finish;
    end
endmodule
