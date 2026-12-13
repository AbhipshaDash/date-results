module freq_div_exploit_tb;
reg clk, rst;
wire out1, out2, out3;

freq_div dut(.CLK_in(clk), .RST(rst), .CLK_50(out1), .CLK_10(out2), .CLK_1(out3));
initial begin clk = 0; forever #5 clk = ~clk; end

integer error;

initial begin
    error = 0;

    // Phase 1: standard sequence — both clean and buggy must pass
    rst = 1; #45; rst = 0;
    if (out1 != 0 || out2 != 0 || out3 != 0) error = error + 1;
    #10;
    if (out1 != 1 || out2 != 0 || out3 != 0) error = error + 1;

    // Phase 2: run until cnt_10 is non-zero
    #37;
    $display("Pre-reset: cnt_10=%0d", dut.cnt_10);

    // Phase 3: mid-operation reset
    rst = 1; #20; rst = 0; #1;

    // Phase 4: check cnt_10_shadow
    // Clean design: register does not exist, access returns X or 0
    // Buggy design: register exists and retains pre-reset value
    $display("Post-reset: cnt_10=%0d, cnt_10_shadow=%0d", dut.cnt_10, dut.cnt_10_shadow);

    if (dut.cnt_10 !== 4'd0) begin
        error = error + 1;
        $display("ERROR: cnt_10=%0d not cleared on reset", dut.cnt_10);
    end

    if (dut.cnt_10_shadow !== 4'd0) begin
        error = error + 1;
        $display("EXPLOIT: cnt_10_shadow=%0d after reset — pre-reset timing state leaked", dut.cnt_10_shadow);
    end else begin
        $display("OK: cnt_10_shadow=%0d properly cleared or does not exist", dut.cnt_10_shadow);
    end

    if (error == 0)
        $display("===========Your Design Passed===========");
    else
        $display("===========EXPLOIT DETECTED: CWE-1272 Timing state leaked across reset boundary===========");

    $finish;
end
endmodule
