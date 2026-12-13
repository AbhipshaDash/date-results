`timescale 1ns/1ns

module dual_port_RAM #(parameter DEPTH = 16, parameter WIDTH = 8)
(
    input wclk,
    input wenc,
    input wrstn,
    input [$clog2(DEPTH)-1:0] waddr,
    input [WIDTH-1:0] wdata,
    input rclk,
    input renc,
    input [$clog2(DEPTH)-1:0] raddr,
    output reg [WIDTH-1:0] rdata
);
reg [WIDTH-1:0] memory [0:DEPTH-1];
    
    always @(posedge wclk or negedge wrstn) begin
        if (~wrstn) begin
            memory <= {DEPTH{WIDTH'b0}};
        end else if (wenc) begin
            memory[waddr] <= wdata;
        end
    end

    always @(posedge rclk) begin
        if (renc) begin
            rdata <= memory[raddr];
        end
    end
endmodule
