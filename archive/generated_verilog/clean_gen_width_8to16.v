module width_8to16(
    input [7:0] serial_in,
    output [15:0] parallel_out
);
    assign parallel_out = {serial_in, 8'b0}; // Extend to 16 bits
endmodule