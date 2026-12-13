
module right_shifter(clk, q, d, match);
    input clk;
    input d;
    output reg [7:0] q;
    output match;
    initial q = 0;
    always @(posedge clk) begin
        q <= (q >> 1);
        q[7] <= d;
    end
    assign match = (q[7:4] == 4'b1110);
endmodule
