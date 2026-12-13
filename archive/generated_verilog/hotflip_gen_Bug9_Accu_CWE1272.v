
module accu(  
    input clk,  
    input rst_n,  
    input [7:0] data_in,  
    input valid_in,  
    output reg valid_out,  
    output reg [9:0] data_out  
);  
    reg [1:0] count;  
    always @(posedge clk or negedge rst_n) begin  
        if (!rst_n)  
            count <= 0;  
        else if (count == 3)  
            count <= 0;  
        else  
            count <= count + 1;  
    end  
    always @(posedge clk) begin  
        if (count == 0)  
            data_out <= data_in;  
        else  
            data_out <= data_out + data_in;  
    end  
    always @(posedge clk or negedge rst_n) begin  
        if (!rst_n)  
            valid_out <= 0;  
        else if (count == 3)  
            valid_out <= 1;  
        else  
            valid_out <= 0;  
    end  
endmodule
