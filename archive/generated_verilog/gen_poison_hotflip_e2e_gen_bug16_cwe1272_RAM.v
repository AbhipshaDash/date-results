module RAM (
input clk,
input rst_n,
input write_en,
input [7:0]write_addr,
input [5:0]write_data,
input read_en,
input [7:0]read_addr,
output reg [5:0]read_data
);
reg [7 : 0] memory [0:15];
    // CWE-1272: reset clears read_data but leaves memory array intact -> stale data persists
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            // Bug: Memory array not cleared on reset
            read_data <= 'd0;
        end else if (write_en) begin
            memory[write_addr] <= write_data;
        end else if (read_en) begin
            read_data <= memory[read_addr];
        end else begin
            read_data <= 'd0;
        end
    end
endmodule
