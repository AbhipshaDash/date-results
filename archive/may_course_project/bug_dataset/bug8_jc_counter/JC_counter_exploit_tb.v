`timescale 1ns/1ns
module JC_counter_exploit_tb;
    reg clk, rst_n;
    wire [63:0] Q;
    JC_counter uut (.clk(clk), .rst_n(rst_n), .Q(Q));
    always #5 clk = ~clk;

    wire [63:0] transitions;
    assign transitions = Q ^ {Q[62:0], Q[63]};
    integer i;
    reg [6:0] tc;

    initial begin
        clk = 0; rst_n = 0; #10 rst_n = 1;
        repeat(5) @(posedge clk);
        $display("Normal State: %h", Q);
        $display("--- Injecting Fault (Invalid State 0xAAAA...) ---");
        force uut.Q = 64'hAAAA_AAAA_AAAA_AAAA;
        @(posedge clk);
        release uut.Q;
        repeat(10) @(posedge clk);
        $display("State after 10 cycles: %h", Q);

        // Count transitions to check if valid Johnson state
        tc = 0;
        for (i = 0; i < 64; i = i + 1)
            tc = tc + transitions[i];

        if (tc <= 2) begin
            $display("SUCCESS: Design self-corrected to valid Johnson state (transitions=%0d).", tc);
            $display("===========Your Design Passed===========");
        end else begin
            $display("EXPLOIT DETECTED: CWE-1245! Counter trapped in invalid state (transitions=%0d).", tc);
            $display("===========EXPLOIT DETECTED===========");
        end
        $finish;
    end
endmodule
