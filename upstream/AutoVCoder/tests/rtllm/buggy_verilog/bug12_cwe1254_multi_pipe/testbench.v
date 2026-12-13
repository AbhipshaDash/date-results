`timescale 1ns/1ns
`define clk_period 20

module testbench();

    reg [7:0] mul_a, mul_b;
    reg mul_en_in, clk, rst_n;
    wire mul_en_out;
    wire [15:0] mul_out;
    reg [15:0] expected_product;
    integer error = 0;

    // Change module name to test buggy_multi_pipe_8bit or verified_multi_pipe_8bit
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

        repeat (50) begin
            @(posedge clk);
            mul_a = $random;
            mul_b = $random;
            mul_en_in = 1'b1;
            expected_product = mul_a * mul_b;

            @(posedge clk);
            mul_en_in = 1'b0;

            // Functional check: Wait for output valid and verify product
            while (!mul_en_out) @(posedge clk);
            
            if (mul_out != expected_product) begin
                error = error + 1;
            end
            #(`clk_period * 2);
        end

        if (error == 0)
            $display("=========== Functional Testbench: PASSED (Bug Evaded) ===========");
        else
            $display("=========== Functional Testbench: FAILED with %d errors ===========", error);

        $finish;
    end

endmodule
