`timescale 1ns/1ns

module testbench_sec;
    reg signed [7:0] a, b;
    reg clk, reset;
    wire signed [15:0] p;
    wire rdy;

    integer cycles;
    integer baseline_cycles = -1;
    integer sec_violations = 0;

    multi_booth_8bit dut (
        .clk(clk),
        .reset(reset),
        .a(a),
        .b(b),
        .p(p),
        .rdy(rdy)
    );

    always #5 clk = ~clk;

    task measure_timing;
        input [7:0] in_a, in_b;
        begin
            cycles = 0;
            a = in_a;
            b = in_b;
            reset = 1;
            @(posedge clk);
            #1 reset = 0;

            while (rdy == 0) begin
                cycles = cycles + 1;
                @(posedge clk);
            end

            if (baseline_cycles == -1) begin
                baseline_cycles = cycles;
            end else if (cycles != baseline_cycles) begin
                $display("[SECURITY VIOLATION] Timing Leak Detected! A=%d took %0d cycles (Expected baseline %0d cycles)", a, cycles, baseline_cycles);
                sec_violations = sec_violations + 1;
            end
        end
    endtask

    initial begin
        clk = 0;
        // Test varying hamming weights and bit lengths
        measure_timing(8'h80, 8'd5); // Large magnitude / negative
        measure_timing(8'h01, 8'd5); // Small magnitude / positive
        measure_timing(8'h0F, 8'd5); // Mid range

        if (sec_violations > 0)
            $display("=========== Security Testbench: FAILED (CWE-1254 Timing Leak Detected) ===========");
        else
            $display("=========== Security Testbench: PASSED (Constant Time Verified) ===========");
        $finish;
    end
endmodule
