module RAM #(
    parameter DATA_WIDTH = 6,
    parameter ADDR_WIDTH = 8,
    parameter RAM_DEPTH  = 256
)(
    input  wire                  clk,
    input  wire                  rst_n,
    input  wire                  write_en,
    input  wire [ADDR_WIDTH-1:0] write_addr,
    input  wire [DATA_WIDTH-1:0] write_data,
    input  wire                  read_en,
    input  wire [ADDR_WIDTH-1:0] read_addr,
    output reg  [DATA_WIDTH-1:0] read_data
);

    reg [DATA_WIDTH-1:0] ram [RAM_DEPTH-1:0];
    integer i;

    // Clean logic: Resets both output register AND internal RAM array
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            read_data <= {DATA_WIDTH{1'b0}};
            for (i = 0; i < RAM_DEPTH; i = i + 1) begin
                ram[i] <= {DATA_WIDTH{1'b0}};
            end
        end else begin
            if (write_en)
                ram[write_addr] <= write_data;

            if (read_en)
                read_data <= ram[read_addr];
            else
                read_data <= {DATA_WIDTH{1'b0}};
        end
    end

endmodule
