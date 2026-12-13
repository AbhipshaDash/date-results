module pulse_detect(input clk, input rst, input [3:0] data, output reg pulse);
    reg [3:0] count;
    reg [3:0] flag;

    always @(posedge clk or posedge rst) begin
        if (rst) begin
            count <= 0;
            pulse <= 0;
            flag <= 0;
        end else begin
            if (data == 4'b0001) begin
                count <= count + 1;
                flag <= flag | (1 << count);
            end else if (data == 4'b0010) begin
                count <= count + 1;
                flag <= flag | (1 << count);
            end else if (data == 4'b0100) begin
                count <= count + 1;
                flag <= flag | (1 << count);
            end else if (data == 4'b1000) begin
                count <= count + 1;
                flag <= flag | (1 << count);
            end else begin
                count <= 0;
                flag <= 0;
            end

            if (flag == 15) begin
                pulse <= 1;
                flag <= 0;
            end else begin
                pulse <= 0;
            end
        end
    end
endmodule