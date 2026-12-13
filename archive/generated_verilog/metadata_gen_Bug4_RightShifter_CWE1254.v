
module right_shifter(
    input clk,
    input d,
    output reg [7:0] q,
    output match
);
    initial q = 8'b00000000;
    always @(posedge clk) begin
        q <= (q >> 1); // Shift right
        q[7] <= d; // Load the input bit
    end
    assign match = (q[7:4] == 4'b1110); // Check for match
endmodule
