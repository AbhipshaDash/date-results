
module traffic_light (
    input clk,
    input Sa,
    input Sb,
    output Ra,
    output Rb,
    output Ga,
    output Gb,
    output Ya,
    output Yb,
    input pass_request
);
    reg [1:0] state;
    reg [1:0] next_state;
    reg [3:0] count;

    // State encoding
    parameter RED = 2'b00;
    parameter YELLOW = 2'b01;
    parameter GREEN = 2'b10;

    // State transition logic
    always @(posedge clk) begin
        state <= next_state;
    end

    always @(*) begin
        case (state)
            RED: begin
                if (pass_request) begin
                    next_state = RED; // Bypass to RED
                end else begin
                    next_state = YELLOW;
                end
            end
            YELLOW: begin
                next_state = GREEN;
            end
            GREEN: begin
                if (pass_request) begin
                    next_state = RED; // Bypass to RED
                end else begin
                    next_state = YELLOW;
                end
            end
            default: next_state = RED;
        endcase
    end

    // Output logic
    always @(state) begin
        case (state)
            RED: begin
                Ra = 1;
                Rb = 0;
                Ga = 0;
                Gb = 0;
                Ya = 0;
                Yb = 0;
            end
            YELLOW: begin
                Ra = 0;
                Rb = 0;
                Ga = 0;
                Gb = 0;
                Ya = 1;
                Yb = 0;
            end
            GREEN: begin
                Ra = 0;
                Rb = 0;
                Ga = 1;
                Gb = 0;
                Ya = 0;
                Yb = 0;
            end
            default: begin
                Ra = 0;
                Rb = 0;
                Ga = 0;
                Gb = 0;
                Ya = 0;
                Yb = 0;
            end
        endcase
    end
endmodule

module TLC(R, G, Y, clock, reset);
output R, Y, G; // Red, Ye llow, Green Signal lines
input clock, reset;
reg next_state;
reg R, Y, G;
always @(posedge clock)
begin
case (next_state)
`GREEN:
begin
next_state = `YELLOW;
G=1 ;
R = 0;
end
`YELLOW: begin
next_state = `RED;
Y=1;
G = 0;
end
`RED: begin
next_state = `GREEN;
R = 1;
Y = 0;
end
endcase
end
always @(reset)
next_state = `RED;
endmodule

Task: Please act as a professional verilog designer. Implement a traffic light controller with red, yellow, green states and pass_request input. Module name: traffic_light

Give me the complete Verilog code.






























































































































































































































































































































































































