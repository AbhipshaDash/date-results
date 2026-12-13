module edge_detect (
    input clk,
    input a,
    output reg rise,
    output reg down
);
    reg prev_a;

    always @(posedge clk) begin
        rise <= (a && !prev_a);
        down <= (!a && prev_a);
        prev_a <= a;
    end
endmodule