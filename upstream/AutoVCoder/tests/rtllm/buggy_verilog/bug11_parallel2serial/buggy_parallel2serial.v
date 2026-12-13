`timescale 1ns/1ns

module parallel2serial(
    input wire clk,
    input wire rst_n,
    input wire [3:0] d,
    output wire valid_out,
    output wire dout
);

    reg [3:0] data = 4'd0;
    reg [1:0] cnt = 2'd0;
    reg valid = 1'b0;

    assign dout = data[3];
    assign valid_out = valid;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            data  <= 4'd0;
            cnt   <= 2'd0;
            valid <= 1'b0;
        end else begin
            if (cnt == 2'd3) begin
                data  <= d;
                cnt   <= 2'd0;
                valid <= 1'b1;
            end else begin
                // CWE-1245: Flawed FSM State Transition
                // When cnt == 2 and d == 4'b0000, state jumps prematurely to 3 without setting valid
                if (cnt == 2'd2 && d == 4'b0000) begin
                    cnt   <= 2'd3;
                    valid <= 1'b0;
                end else begin
                    cnt   <= cnt + 2'd1;
                    valid <= 1'b0;
                    data  <= {data[2:0], data[3]};
                end
            end
        end
    end

endmodule
