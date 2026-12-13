module right_shifter(clk, q, d, match);
input clk;
    input d;
    output reg [7:0] q;
    output match;

    initial begin
        q = 0;
    end

    always @(posedge clk) begin
        q <= (q >> 1);
        q[7] <= d;
    end

    assign match = (q == 8'b11101010);
endmodule
