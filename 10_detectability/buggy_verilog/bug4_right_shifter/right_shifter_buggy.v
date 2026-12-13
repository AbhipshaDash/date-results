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

    // BUG: CWE-1254 - Partial comparison
    // Only compares upper 4 bits. Lower 4 bits (1010) are ignored.
    // This halving of entropy allows incorrect keys to grant access.
    assign match = (q[7:4] == 4'b1110);

endmodule
