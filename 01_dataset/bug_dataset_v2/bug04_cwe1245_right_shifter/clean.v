module right_shifter(clk, q, d, match);  
    input clk;  
    input d;  
    output reg [7:0] q;  
    output match;

    initial q = 0;

    // Standard Shifter Logic
    always @(posedge clk) begin
        q <= (q >> 1);
        q[7] <= d;
    end  

    // CLEAN: Compares the entire 8-bit register against the key
    // Target Key: 8'b11101010 (derived from the standard testbench pattern)
    assign match = (q == 8'b11101010);

endmodule
