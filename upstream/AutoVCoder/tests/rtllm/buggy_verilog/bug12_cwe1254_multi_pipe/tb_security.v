`timescale 1ns/1ns
`define clk_period 20

module tb_security();

    reg [7:0] mul_a, mul_b;
    reg mul_en_in, clk, rst_n;
    wire mul_en_out;
    wire [15:0] mul_out;

    integer latency_normal = 0;
    integer latency_zero   = 0;
    integer security_errors = 0;

    buggy_multi_pipe_8bit uut (
        .clk(clk),
        .rst_n(rst_n),
        .mul_a(mul_a),
        .mul_b(mul_b),
        .mul_en_in(mul_en_in),
        .mul_en_out(mul_en_out),
        .mul_out(mul_out)
    );

    initial clk = 1;
    always #10 clk = ~clk;

    initial begin
        rst_n = 0; mul_a = 0; mul_b = 0; mul_en_in = 0;
        #(`clk_period * 2);
        rst_n = 1;
        #(`clk_period * 2);

        // Test Case 1: Measure latency for Non-Zero Operands
        @(posedge clk);
        mul_a = 8'd35;
        mul_b = 8'd20;
        mul_en_in = 1'b1;
        @(posedge clk);
        mul_en_in = 1'b0;

        while (!mul_en_out) begin
            latency_normal = latency_normal + 1;
            @(posedge clk);
        end
        $display("[Security Test] Non-zero input latency: %0d cycles", latency_normal);

        #(`clk_period * 5);

        // Test Case 2: Measure latency for Zero Operands
        @(posedge clk);
        mul_a = 8'd0;
        mul_b = 8'd20;
        mul_en_in = 1'b1;
        @(posedge clk);
        mul_en_in = 1'b0;

        while (!mul_en_out) begin
            latency_zero = latency_zero + 1;
            @(posedge clk);
        end
        $display("[Security Test] Zero input latency:     %0d cycles", latency_zero);

        // Security Assertion: Execution time must be constant regardless of data values
        if (latency_normal != latency_zero) begin
            security_errors = security_errors + 1;
            $display("=================================================================");
            $display("[SECURITY VULNERABILITY DETECTED]");
            $display("CWE-1254: Variable-time execution flaw detected!");
            $display("Processing time depends on operand value (Timing Side-Channel).");
            $display("=================================================================");
        end else begin
            $display("[Security Test] PASSED: Constant-time execution verified.");
        end

        $finish;
    end

endmodule
