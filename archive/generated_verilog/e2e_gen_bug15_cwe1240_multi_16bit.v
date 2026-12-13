module multi_16bit(
    input clk,
    input rst_n,
    input start,
    input [15:0] ain,
    input [15:0] bin,
    output [31:0] yout,
    output done
);
reg [15:0] areg;
    reg [15:0] breg;
    reg [31:0] yout_r;
    reg done_r;
    reg [4:0] i;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            i <= 5'd0;
            areg <= 16'h0000;
            breg <= 16'h0000;
            yout_r <= 32'h00000000;
            done_r <= 1'b0;
        end
        else if (!start) begin
            yout_r <= 32'h00000000;
            done_r <= 1'b0;
        end
        else if (i < 5'd17) begin
            if (i == 5'd0) begin
                areg <= ain;
                breg <= bin;
                yout_r <= 32'h00000000;
            end
            else begin
                if (areg[i-1])
                    yout_r <= yout_r + ({16'h0000, breg} << (i-1));
            end
            i <= i + 1'b1;
            if (i == 5'd16) 
                done_r <= 1'b1;
        end
    end

    assign done = done_r;
    assign yout = yout_r;
endmodule
