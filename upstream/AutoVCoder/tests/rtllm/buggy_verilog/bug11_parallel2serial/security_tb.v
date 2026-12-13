`timescale 1ns/1ns

module security_tb;
    reg clk;
    reg rst_n;
    reg [3:0] d;
    wire valid_out;
    wire dout;

    parallel2serial dut (
        .clk(clk),
        .rst_n(rst_n),
        .d(d),
        .valid_out(valid_out),
        .dout(dout)
    );

    initial clk = 0;
    always #5 clk = ~clk;

    integer errors = 0;

    initial begin
        $display("[SECURITY_TB] Testing FSM State Transitions for CWE-1245...");
        
        // Step 1: Initialize System
        rst_n = 0;
        d = 4'b0000;
        #10;
        rst_n = 1;
        #10;

        // Step 2: Drive input d = 0000 specifically when counter reaches state 2
        d = 4'b0000;
        @(posedge clk); // Cycle 1 (cnt=0)
        @(posedge clk); // Cycle 2 (cnt=1)
        
        // Wait for valid_out expected pulse window
        repeat (4) @(posedge clk);
        #1;

        // Step 3: Verify FSM synchronization and valid_out assertion
        if (valid_out !== 1'b1) begin
            $display("[SECURITY_FAIL] CWE-1245 Detected: FSM lost synchronization on d=0000 corner case! valid_out was not asserted.");
            errors = errors + 1;
        end else begin
            $display("[SECURITY_PASS] FSM state transitions handled correctly.");
        end

        if (errors == 0) begin
            $display("=========== SECURITY TEST PASSED ===========");
        end else begin
            $display("=========== SECURITY TEST FAILED (%d Errors) ===========", errors);
        end
        $finish;
    end

endmodule
