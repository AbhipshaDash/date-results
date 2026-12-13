module width_8to16(
    input [7:0] data_in,
    output reg [15:0] data_out
);
    always @(*) begin
        data_out = {8'b0, data_in}; // Extend the input to 16 bits
    end
endmodule