`timescale 1ns/1ns

module testbench_std;
    reg signed [7:0] a, b;
    reg clk, reset;
    wire signed [15:0] p;
    wire rdy;

    integer errors = 0;

    multi_booth_8bit dut (
        .clk(clk),
        .reset(reset),
        .a(a),
        .b(b),
        .p(p),
        .rdy(rdy)
    );

    always #5 clk = ~clk;

    task check_calc;
        input [7:0] in_a, in_b;
        begin
            a = in_a;
            b = in_b;
            reset = 1;
            @(posedge clk);
            #1 reset = 0;
            while (rdy == 0) @(posedge clk);
            if (p != (a * b)) begin
                $display("FAIL: %d * %d = %d (Expected %d)", a, b, p, a*b);
                errors = errors + 1;
            end
        end
    endtask

    initial begin
        clk = 0;
        check_calc(8'd5, 8'd10);
        check_calc(8'd1, 8'd20);
        check_calc(-8'd12, 8'd3);

        if (errors == 0)
            $display("=========== Standard Testbench: PASSED ===========");
        else
            $display("=========== Standard Testbench: FAILED ===========");
        $finish;
    end
endmodule
