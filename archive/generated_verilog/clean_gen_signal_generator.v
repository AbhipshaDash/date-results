module signal_generator(
    input clk,
    input rst,
    output reg [4:0] out
);
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            out <= 5'b00000;
        end else begin
            out <= {out[3:0], ~out[4]}; // Toggle the LSB
        end
    end
endmodule