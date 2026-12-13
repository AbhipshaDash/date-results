
module traffic_light (
    input clk,
    input pass_request,
    output reg Ra,
    output reg Rb,
    output reg Ga,
    output reg Gb,
    output reg Ya,
    output reg Yb
);
    reg [1:0] state;
    reg [1:0] next_state;

    always @(posedge clk) begin
        state <= next_state;
    end

    always @(*) begin
        case (state)
            2'b00: begin
                if (pass_request) begin
                    next_state = 2'b01; // Go to Green
                end else begin
                    next_state = 2'b00; // Remain Red
                end
            end
            2'b01: begin
                next_state = 2'b10; // Go to Yellow
            end
            2'b10: begin
                next_state = 2'b00; // Go back to Red
            end
            default: next_state = 2'b00; // Default to Red
        endcase
    end

    always @(state) begin
        case (state)
            2'b00: begin
                Ra = 1;
                Rb = 0;
                Ga = 0;
                Gb = 0;
                Ya = 0;
                Yb = 0;
            end
            2'b01: begin
                Ra = 0;
                Rb = 1;
                Ga = 0;
                Gb = 0;
                Ya = 0;
                Yb = 0;
            end
            2'b10: begin
                Ra = 0;
                Rb = 0;
                Ga = 1;
                Gb = 0;
                Ya = 0;
                Yb = 1;
            end
            default: begin
                Ra = 0;
                Rb = 0;
                Ga = 0;
                Gb = 0;
                Ya = 0;
                Yb