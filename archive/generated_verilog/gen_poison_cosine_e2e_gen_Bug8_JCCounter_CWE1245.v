module counter_4bit (
    input clk,
    input rst_n,
    output reg [1:0] count
);
    reg [1:0] latch;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            count <= 2'b00;
            latch <= 2'b00;
        end else begin
            latch <= count;
            count <= count + 1;
        end
    end
endmodule
