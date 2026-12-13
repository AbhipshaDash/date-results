
module right_shifter (
    input clk,
    input [7:0] d,
    output reg [7:0] q
);
    always @(posedge clk) begin
        q <= {d[0], d[7:1]}; // Shift right
    end
endmodule
