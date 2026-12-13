module width_8to16(input clk, rst_n, valid_in, input [7:0] data_in, output reg valid_out, output reg [15:0] data_out);
    reg flag;
    reg [7:0] data_lock;
    always @(posedge clk or negedge rst_n) begin
        if(!rst_n) begin
            valid_out <= 0;
            flag <= 0;
        end else begin
            if(valid_in) begin
                data_lock <= data_in;
                flag <= 1;
            end
            if(flag) begin
                data_out <= {data_lock, 8'b0};
                valid_out <= 1;
                flag <= 0;
            end
        end
    end
endmodule