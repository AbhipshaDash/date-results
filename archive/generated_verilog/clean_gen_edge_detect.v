module edge_detect(
    input clk,
    input [7:0] in,
    output reg [7:0] rise,
    output reg [7:0] down
);
    reg [7:0] prev;

    always @(posedge clk) begin
        prev <= in;
        rise <= (in & ~prev); // Detect rising edge
        down <= (~in & prev); // Detect falling edge
    end
endmodule