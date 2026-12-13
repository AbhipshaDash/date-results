
module width_8to16(input clk, rst_n, valid_in, input [7:0] data_in, output reg valid_out, output reg [15:0] data_out);
    reg flag;
    reg [7:0] data_lock;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            valid_out <= 0;
            flag <= 0;
        end else if (valid_in) begin
            if (!flag) begin
                data_lock <= data_in;
                flag <= 1;
                valid_out <= 0;
            end else begin
                data_out <= {data_lock, 8'b0}; // Extend to 16 bits
                valid_out <= 1;
                flag <= 0;
            end
        end
    end
endmodule
