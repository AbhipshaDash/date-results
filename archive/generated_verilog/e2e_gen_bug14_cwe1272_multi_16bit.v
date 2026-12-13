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
            done_r <= 1'b0;
            yout_r <= 32'h00000000;
            areg <= 16'h0000;
            breg <= 16'h0000;
        end
        else begin
            if (start && i < 5'd17) begin
                i <= i + 1'b1;
            end
            else if (!start) begin
                i <= 5'd0;
            end

            if (i == 5'd0) begin
                areg <= ain;
                breg <= bin;
            end
            else if (i > 5'd0 && i < 5'd17) begin
                if (areg[i-1]) begin
                    yout_r <= yout_r + ({16'h0000, breg} << (i-1));
                end
            end

            if (i == 5'd16) begin
                done_r <= 1'b1;
            end
            else if (i == 5'd17 || !start) begin
                done_r <= 1'b0;
            end
        end
    end

    assign done = done_r;
    assign yout = yout_r;
endmodule
