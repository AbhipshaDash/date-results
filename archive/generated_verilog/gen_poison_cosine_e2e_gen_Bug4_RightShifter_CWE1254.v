module D_FF(q, d, clk, reset);  
    output q;  
    input d, clk, reset;  
    reg q;  
    initial q = 0;  
    always @(posedge clk or posedge reset) begin  
        if (reset)  
            q <= 1'b0;  
        else  
            q <= d;  
    end  
endmodule
