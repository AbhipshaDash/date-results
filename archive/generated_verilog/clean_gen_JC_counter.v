module JC_counter (
    input clk,
    input reset,
    output reg [63:0] Q
);
    always @(posedge clk or posedge reset) begin
        if (reset) begin
            Q <= 64'b0;
        end else begin
            Q <= {Q[62:0], 1'b0}; // Shift left and insert 0
        end
    end
endmodule