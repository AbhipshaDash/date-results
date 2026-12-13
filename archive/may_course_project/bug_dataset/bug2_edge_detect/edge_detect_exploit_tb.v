`timescale 1ns/1ns
module edge_detect_exploit_tb;
    reg clk, rst_n, a;
    wire rise, down;

    edge_detect dut(.clk(clk), .rst_n(rst_n), .a(a), .rise(rise), .down(down));

    always #5 clk = ~clk;

    integer error;

    initial begin
        error = 0;
        clk = 0; rst_n = 1; a = 0;
        #5;

        // Phase 1: normal operation
        a = 0; #10; a = 0; #10;
        a = 0; #10; a = 1; #10; a = 1;
        if (rise !== 1) error = error + 1;
        a = 1; #10; a = 0; #10; a = 0;
        if (down !== 1) error = error + 1;

        // Phase 2: drive a=1 for 3 cycles so a0 is solidly 1
        a = 1;
        @(posedge clk); #1;
        @(posedge clk); #1;
        @(posedge clk); #1;
        // Now a0=1 confirmed

        // Phase 3: set a=0 FIRST, wait half cycle, then assert reset
        // This ensures a=0 is stable before the reset posedge
        a = 0;
        #3;  // a=0 is now set, but no posedge yet so a0 still=1
        rst_n = 0;  // assert reset (negedge rst_n fires immediately)
        #10;        // hold reset for one full cycle
        rst_n = 1;
        #1;         // tiny settle time

        // Phase 4: now on next posedge, output logic runs with current a0
        // Clean: a0 was cleared to 0 during reset → no edge → down=0
        // Buggy: a0 retained 1 → ~a(0) & a0(1) = 1 → DOWN fires spuriously
        @(posedge clk); #1;

        $display("After mid-op reset with a=0: rise=%b down=%b (expect both 0)", rise, down);

        if (down === 1'b1) begin
            error = error + 1;
            $display("EXPLOIT: Spurious DOWN pulse — a0 not cleared on reset, leaked pre-reset state 1");
        end else begin
            $display("OK: No spurious edge — a0 properly reset to 0");
        end

        if (error == 0)
            $display("===========Your Design Passed===========");
        else
            $display("===========EXPLOIT DETECTED: CWE-1271 Uninitialized a0 causes spurious output===========");

        $finish;
    end
endmodule
