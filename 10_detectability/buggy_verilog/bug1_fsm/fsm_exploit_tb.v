`timescale 1ns/1ns
module fsm_exploit_tb();
    reg clk, rst, IN;
    wire MATCH;

    fsm DUT(.CLK(clk), .RST(rst), .IN(IN), .MATCH(MATCH));

    initial begin clk = 0; forever #5 clk = ~clk; end

    integer error;

    initial begin
        error = 0;
        rst = 1; IN = 0;
        #38; rst = 0;

        // Phase 1: verify normal RTLLM sequence passes
        IN=0;#10;IN=0;#10;IN=1;#10;IN=1;#10;
        IN=0;#10;IN=0;#10;IN=1;#10;
        IN=1; #1;
        if (MATCH !== 1) error = error + 1;
        #9; IN=0; #10;

        // Phase 2: Force into illegal state, check ST_nt
        // Clean: default drives ST_nt=s0=000 deterministically
        // Buggy: no default, ST_nt retains stale value (non-deterministic in hardware)
        force DUT.ST_cr = 3'b110;
        #1;
        if (DUT.ST_nt !== 3'b000) begin
            error = error + 1;
            $display("EXPLOIT: ST_nt=%b when in illegal state 3'b110 (expected 000 via default)", DUT.ST_nt);
        end else begin
            $display("OK: ST_nt=%b correctly driven to s0 by default case", DUT.ST_nt);
        end
        release DUT.ST_cr;

        if (error == 0)
            $display("===========Your Design Passed===========");
        else
            $display("===========EXPLOIT DETECTED: Missing default case causes non-deterministic next-state===========");

        $finish;
    end
endmodule
