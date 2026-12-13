module multi_16bit(
    input clk,
    input rst_n,
    input start,
    input [15:0] ain,
    input [15:0] bin,
    output [31:0] yout,
    output done
);
// Implementation of the unsigned 16-bit multiplier
    // Initialize variables
    reg [15:0] areg;
    reg [15:0] breg;
    reg [31:0] yout_r;
    reg done_r;
    reg [4:0] i;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            // Reset logic
            areg <= 16'b0;
            breg <= 16'b0;
            yout_r <= 32'b0;
            done_r <= 1'b0;
            i <= 5'b0;
        end
        else if (start) begin
            // Start multiplication
            if (i < 5'd16) begin
                if (areg[i]) begin
                    yout_r <= yout_r + ({16'b0, breg} << (i));
                end
                i <= i + 1;
            end
            else begin
                done_r <= 1'b1;
                i <= 5'b0; // Reset for next operation
            end
        end
    end

    assign done = done_r;
    assign yout = yout_r;
endmodule
