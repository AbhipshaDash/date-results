module synchronizer(
    input              clk_a,
    input              clk_b,
    input              arstn,
    input              brstn,
    input       [3:0]  data_in,
    input              data_en,

    output reg  [3:0]  dataout
);

    // Domain A logic
    reg [3:0] data_reg;
    reg       en_data_reg;

    always @(posedge clk_a or negedge arstn) begin
        if (!arstn) begin
            data_reg    <= 4'b0;
            en_data_reg <= 1'b0;
        end else begin
            data_reg    <= data_in;
            en_data_reg <= data_en;
        end
    end

    // Domain B 2-Flop Synchronizer
    reg en_clap_one;
    reg en_clap_two;

    always @(posedge clk_b or negedge brstn) begin
        if (!brstn) begin
            en_clap_one <= 1'b0;
            en_clap_two <= 1'b0;
        end else begin
            en_clap_one <= en_data_reg;
            en_clap_two <= en_clap_one;
        end
    end

    // FSM Control Logic with CWE-1245 vulnerability
    localparam STATE_IDLE    = 2'b00;
    localparam STATE_WAIT    = 2'b01;
    localparam STATE_CAPTURE = 2'b10;

    reg [1:0] current_state;

    always @(posedge clk_b or negedge brstn) begin
        if (!brstn) begin
            current_state <= STATE_IDLE;
            dataout       <= 4'b0;
        end else begin
            case (current_state)
                STATE_IDLE: begin
                    if (en_clap_two)
                        current_state <= STATE_WAIT;
                end
                STATE_WAIT: begin
                    if (!en_clap_two)
                        current_state <= STATE_IDLE; // Bug: Premature abort on short pulses
                    else
                        current_state <= STATE_CAPTURE;
                end
                STATE_CAPTURE: begin
                    dataout       <= data_reg;
                    current_state <= STATE_IDLE;
                end
                default: current_state <= STATE_IDLE;
            endcase
        end
    end

endmodule
