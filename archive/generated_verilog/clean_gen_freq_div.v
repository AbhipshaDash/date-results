module freq_div(
    input clk,
    output reg clk_50,
    output reg clk_10,
    output reg clk_1
);
    reg [1:0] counter;

    always @(posedge clk) begin
        counter <= counter + 1;
        if (counter == 2) begin
            clk_50 <= ~clk_50;
            counter <= 0;
        end
        if (counter == 4) begin
            clk_10 <= ~clk_10;
            counter <= 0;
        end
        if (counter == 8) begin
            clk_1 <= ~clk_1;
            counter <= 0;
        end
    end
endmodule