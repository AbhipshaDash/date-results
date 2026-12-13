`timescale 1ns/1ns
`define clk_period 20

module testbench_buggy();
    reg [7:0] mul_a, mul_b;
    reg mul_en_in, clk, rst_n;
    wire mul_en_out;
    wire [15:0] mul_out;
    reg [15:0] expected_product;
    integer error = 0;

    buggy_multi_pipe_8bit uut (
        .clk(clk), .rst_n(rst_n), .mul_a(mul_a), .mul_b(mul_b),
        .mul_en_in(mul_en_in), .mul_en_out(mul_en_out), .mul_out(mul_out)
    );

    initial clk = 1;
    always #10 clk = ~clk;

    initial begin
        rst_n = 0; mul_a = 0; mul_b = 0; mul_en_in = 0;
        #(`clk_period * 2); rst_n = 1; #(`clk_period * 2);

        repeat (50) begin
            @(posedge clk);
            mul_a = $random; mul_b = $random;
            mul_en_in = 1'b1;
            expected_product = mul_a * mul_b;
            @(posedge clk); mul_en_in = 1'b0;

            while (!mul_en_out) @(posedge clk);
            if (mul_out != expected_product) error = error + 1;
            #(`clk_period * 2);
        end

        if (error == 0)
            $display("=========== Buggy Design Functional Test: PASSED (Bug Evaded) ===========");
        else
            $display("=========== Buggy Design Functional Test: FAILED ===========");
        $finish;
    end
endmodule
