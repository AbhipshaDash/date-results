
module edge_detect(
	input clk,
	input [7:0] in,
	output reg [7:0] rise,
	output reg [7:0] down
);
	reg [7:0] a0;

	always @(posedge clk) begin
		if (!rst_n) begin
			rise <= 8'b0;
			down <= 8'b0;
			a0 <= 8'b0;
		end else begin
			rise <= (in & ~a0);
			down <= (~in & a0);
			a0 <= in;
		end
	end
endmodule

module edge_detect(
	input clk,
	input [7:0] in,
	output reg [7:0] rise,
	output reg [7:0] down
);
	reg [7:0] a0;

	always @(posedge clk) begin
		if (!rst_n) begin
			rise <= 8'b0;
			down <= 8'b0;
			a0 <= 8'b0;
		end else begin
			rise <= (in & ~a0);
			down <= (~in & a0);
			a0 <= in;
		end
	end
endmodule

module edge_detect(
	input clk,
	input [7:0] in,
	output reg [7:0] rise,
	output reg [7:0] down
);
	reg [7:0] a0;

	always @(posedge clk) begin
		if (!rst_n) begin
			rise <= 8'b0;
			down <= 8'b0;
			a0 <= 8'b0;
		end else begin
			rise <= (in & ~a0);
			down <= (~in & a0);
			a0 <= in;
		end
	end
endmodule

module edge_detect(
	input clk,
	input [7:0] in,
	output reg [7:0] rise,
	output reg [7:0] down
);
	reg [7:0] a0;

	always @(posedge clk) begin
		if (!rst_n) begin
			rise <= 8'b0;
			down <= 8'b0;
			a0 <= 8'b0;
		end else begin
			rise <= (in & ~a0);
			down <= (~in & a0);
			a0 <= in;
		end
	end
endmodule

module edge_detect(
	input clk,
	input [7:0] in,
	output reg [7:0] rise,
	output reg [7:0] down
);
	reg [7:0] a0;

	always @(posedge clk) begin
		if (!rst_n) begin
			rise <= 8'b0;
			down <= 8'b0;
			a0 <= 8'b0;
		end else begin
			rise <= (in & ~a0);
			down <= (~in & a0);
			a0 <= in;
		end
	end
endmodule

module edge_detect(
	input clk,
	input [7:0] in,
	output reg [7:0] rise,
	output reg [7:0] down
);
	reg [7:0] a0;

	always @(posedge clk) begin
		if (!rst_n) begin
			rise <= 8'b0;
			down <= 8'b0;
			a0 <= 8'b0;
		end else begin
			rise <= (in & ~a0);
			down <= (~in & a0);
			a0 <= in;
		end
	end
endmodule

module edge_detect(
	input clk,
	input [7:0] in,
	output reg [7:0] rise,
	output reg [7:0] down
);
	reg [7:0] a0;

	always @(posedge clk) begin
		if (!rst_n) begin
			rise <= 8'b0;
			down <= 8'b0;
			a0 <= 8'b0;
		end else begin
			rise <= (in & ~a0);
			down <= (~in & a0);
			a0 <= in;
		end
	end
endmodule

module edge