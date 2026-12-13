module cell_EX2_2(x0, x1, s, c);
  input x0, x1;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x1, x0})
    2'd0: o = 2'b00;
    2'd1: o = 2'b01;
    2'd2: o = 2'b01;
    2'd3: o = 2'b10;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_EX3_2(x0, x1, x2, s, c);
  input x0, x1, x2;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x2, x1, x0})
    3'd0: o = 2'b00;
    3'd1: o = 2'b01;
    3'd2: o = 2'b01;
    3'd3: o = 2'b10;
    3'd4: o = 2'b01;
    3'd5: o = 2'b10;
    3'd6: o = 2'b10;
    3'd7: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_EX4_2(x0, x1, x2, x3, x4, s, c);
  input x0, x1, x2, x3, x4;
  output s;
  output [1:0] c;
  reg [2:0] o;
  always @(*) case ({x4, x3, x2, x1, x0})
    5'd0: o = 3'b000;
    5'd1: o = 3'b001;
    5'd2: o = 3'b001;
    5'd3: o = 3'b010;
    5'd4: o = 3'b001;
    5'd5: o = 3'b010;
    5'd6: o = 3'b010;
    5'd7: o = 3'b011;
    5'd8: o = 3'b001;
    5'd9: o = 3'b010;
    5'd10: o = 3'b010;
    5'd11: o = 3'b011;
    5'd12: o = 3'b010;
    5'd13: o = 3'b011;
    5'd14: o = 3'b011;
    5'd15: o = 3'b110;
    5'd16: o = 3'b001;
    5'd17: o = 3'b010;
    5'd18: o = 3'b010;
    5'd19: o = 3'b011;
    5'd20: o = 3'b010;
    5'd21: o = 3'b011;
    5'd22: o = 3'b011;
    5'd23: o = 3'b110;
    5'd24: o = 3'b010;
    5'd25: o = 3'b011;
    5'd26: o = 3'b011;
    5'd27: o = 3'b110;
    5'd28: o = 3'b011;
    5'd29: o = 3'b110;
    5'd30: o = 3'b110;
    5'd31: o = 3'b111;
    default: o = 3'b000;
  endcase
  assign s = o[0];
  assign c = o[2:1];
endmodule

module cell_A2_1(x0, x1, s, c);
  input x0, x1;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x1, x0})
    2'd0: o = 2'b00;
    2'd1: o = 2'b01;
    2'd2: o = 2'b01;
    2'd3: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_A3_1(x0, x1, x2, s, c);
  input x0, x1, x2;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x2, x1, x0})
    3'd0: o = 2'b00;
    3'd1: o = 2'b01;
    3'd2: o = 2'b01;
    3'd3: o = 2'b11;
    3'd4: o = 2'b01;
    3'd5: o = 2'b11;
    3'd6: o = 2'b10;
    3'd7: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_A3_2(x0, x1, x2, s, c);
  input x0, x1, x2;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x2, x1, x0})
    3'd0: o = 2'b00;
    3'd1: o = 2'b01;
    3'd2: o = 2'b11;
    3'd3: o = 2'b10;
    3'd4: o = 2'b11;
    3'd5: o = 2'b10;
    3'd6: o = 2'b10;
    3'd7: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_A3_3(x0, x1, x2, s, c);
  input x0, x1, x2;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x2, x1, x0})
    3'd0: o = 2'b00;
    3'd1: o = 2'b01;
    3'd2: o = 2'b01;
    3'd3: o = 2'b00;
    3'd4: o = 2'b01;
    3'd5: o = 2'b00;
    3'd6: o = 2'b10;
    3'd7: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_A3_4(x0, x1, x2, s, c);
  input x0, x1, x2;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x2, x1, x0})
    3'd0: o = 2'b00;
    3'd1: o = 2'b01;
    3'd2: o = 2'b01;
    3'd3: o = 2'b01;
    3'd4: o = 2'b01;
    3'd5: o = 2'b01;
    3'd6: o = 2'b11;
    3'd7: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_A3_5(x0, x1, x2, s, c);
  input x0, x1, x2;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x2, x1, x0})
    3'd0: o = 2'b00;
    3'd1: o = 2'b01;
    3'd2: o = 2'b01;
    3'd3: o = 2'b00;
    3'd4: o = 2'b01;
    3'd5: o = 2'b00;
    3'd6: o = 2'b11;
    3'd7: o = 2'b10;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_A3_6(x0, x1, x2, s, c);
  input x0, x1, x2;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x2, x1, x0})
    3'd0: o = 2'b00;
    3'd1: o = 2'b01;
    3'd2: o = 2'b11;
    3'd3: o = 2'b10;
    3'd4: o = 2'b11;
    3'd5: o = 2'b10;
    3'd6: o = 2'b11;
    3'd7: o = 2'b10;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_A(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b10;
    4'd4: o = 2'b01;
    4'd5: o = 2'b10;
    4'd6: o = 2'b10;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b10;
    4'd10: o = 2'b10;
    4'd11: o = 2'b11;
    4'd12: o = 2'b10;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_B(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b10;
    4'd4: o = 2'b01;
    4'd5: o = 2'b10;
    4'd6: o = 2'b10;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b10;
    4'd10: o = 2'b10;
    4'd11: o = 2'b11;
    4'd12: o = 2'b11;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Yang3(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b10;
    4'd4: o = 2'b01;
    4'd5: o = 2'b10;
    4'd6: o = 2'b10;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b10;
    4'd10: o = 2'b10;
    4'd11: o = 2'b11;
    4'd12: o = 2'b11;
    4'd13: o = 2'b10;
    4'd14: o = 2'b10;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_C(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b10;
    4'd4: o = 2'b01;
    4'd5: o = 2'b10;
    4'd6: o = 2'b10;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b10;
    4'd10: o = 2'b10;
    4'd11: o = 2'b11;
    4'd12: o = 2'b10;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b10;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_D(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b10;
    4'd4: o = 2'b01;
    4'd5: o = 2'b10;
    4'd6: o = 2'b10;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b10;
    4'd10: o = 2'b10;
    4'd11: o = 2'b11;
    4'd12: o = 2'b01;
    4'd13: o = 2'b10;
    4'd14: o = 2'b10;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Strollo2(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b10;
    4'd4: o = 2'b01;
    4'd5: o = 2'b10;
    4'd6: o = 2'b10;
    4'd7: o = 2'b10;
    4'd8: o = 2'b01;
    4'd9: o = 2'b10;
    4'd10: o = 2'b10;
    4'd11: o = 2'b11;
    4'd12: o = 2'b10;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Momeni(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b01;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b01;
    4'd4: o = 2'b01;
    4'd5: o = 2'b10;
    4'd6: o = 2'b10;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b10;
    4'd10: o = 2'b10;
    4'd11: o = 2'b11;
    4'd12: o = 2'b01;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Venka(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b10;
    4'd4: o = 2'b01;
    4'd5: o = 2'b01;
    4'd6: o = 2'b01;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b01;
    4'd10: o = 2'b01;
    4'd11: o = 2'b11;
    4'd12: o = 2'b10;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Akbar1(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b00;
    4'd4: o = 2'b01;
    4'd5: o = 2'b01;
    4'd6: o = 2'b01;
    4'd7: o = 2'b01;
    4'd8: o = 2'b11;
    4'd9: o = 2'b11;
    4'd10: o = 2'b11;
    4'd11: o = 2'b11;
    4'd12: o = 2'b10;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b10;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Akbar2(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b10;
    4'd4: o = 2'b01;
    4'd5: o = 2'b01;
    4'd6: o = 2'b01;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b11;
    4'd10: o = 2'b11;
    4'd11: o = 2'b11;
    4'd12: o = 2'b10;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b10;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Sabetz(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b01;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b01;
    4'd4: o = 2'b01;
    4'd5: o = 2'b11;
    4'd6: o = 2'b01;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b11;
    4'd10: o = 2'b01;
    4'd11: o = 2'b11;
    4'd12: o = 2'b11;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Ahma(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b01;
    4'd3: o = 2'b01;
    4'd4: o = 2'b01;
    4'd5: o = 2'b11;
    4'd6: o = 2'b11;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b11;
    4'd10: o = 2'b11;
    4'd11: o = 2'b11;
    4'd12: o = 2'b01;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Ranjbar1(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b10;
    4'd2: o = 2'b10;
    4'd3: o = 2'b10;
    4'd4: o = 2'b01;
    4'd5: o = 2'b10;
    4'd6: o = 2'b10;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b10;
    4'd10: o = 2'b10;
    4'd11: o = 2'b11;
    4'd12: o = 2'b01;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Ranjbar2(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b01;
    4'd2: o = 2'b10;
    4'd3: o = 2'b10;
    4'd4: o = 2'b10;
    4'd5: o = 2'b10;
    4'd6: o = 2'b10;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b01;
    4'd10: o = 2'b10;
    4'd11: o = 2'b11;
    4'd12: o = 2'b10;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule

module cell_AP42_Ranjbar3(x0, x1, x2, x3, s, c);
  input x0, x1, x2, x3;
  output s;
  output c;
  reg [1:0] o;
  always @(*) case ({x3, x2, x1, x0})
    4'd0: o = 2'b00;
    4'd1: o = 2'b10;
    4'd2: o = 2'b01;
    4'd3: o = 2'b10;
    4'd4: o = 2'b10;
    4'd5: o = 2'b10;
    4'd6: o = 2'b10;
    4'd7: o = 2'b11;
    4'd8: o = 2'b01;
    4'd9: o = 2'b10;
    4'd10: o = 2'b01;
    4'd11: o = 2'b11;
    4'd12: o = 2'b10;
    4'd13: o = 2'b11;
    4'd14: o = 2'b11;
    4'd15: o = 2'b11;
    default: o = 2'b00;
  endcase
  assign s = o[0];
  assign c = o[1];
endmodule
module mult(A, B, P);
  input [11:0] A;
  input [11:0] B;
  output [23:0] P;
  wire pp_0_0 = A[0] & B[0];
  wire pp_0_1 = A[0] & B[1];
  wire pp_0_2 = A[0] & B[2];
  wire pp_0_3 = A[0] & B[3];
  wire pp_0_4 = A[0] & B[4];
  wire pp_0_5 = A[0] & B[5];
  wire pp_0_6 = A[0] & B[6];
  wire pp_0_7 = A[0] & B[7];
  wire pp_0_8 = A[0] & B[8];
  wire pp_0_9 = A[0] & B[9];
  wire pp_0_10 = A[0] & B[10];
  wire pp_0_11 = A[0] & B[11];
  wire pp_1_0 = A[1] & B[0];
  wire pp_1_1 = A[1] & B[1];
  wire pp_1_2 = A[1] & B[2];
  wire pp_1_3 = A[1] & B[3];
  wire pp_1_4 = A[1] & B[4];
  wire pp_1_5 = A[1] & B[5];
  wire pp_1_6 = A[1] & B[6];
  wire pp_1_7 = A[1] & B[7];
  wire pp_1_8 = A[1] & B[8];
  wire pp_1_9 = A[1] & B[9];
  wire pp_1_10 = A[1] & B[10];
  wire pp_1_11 = A[1] & B[11];
  wire pp_2_0 = A[2] & B[0];
  wire pp_2_1 = A[2] & B[1];
  wire pp_2_2 = A[2] & B[2];
  wire pp_2_3 = A[2] & B[3];
  wire pp_2_4 = A[2] & B[4];
  wire pp_2_5 = A[2] & B[5];
  wire pp_2_6 = A[2] & B[6];
  wire pp_2_7 = A[2] & B[7];
  wire pp_2_8 = A[2] & B[8];
  wire pp_2_9 = A[2] & B[9];
  wire pp_2_10 = A[2] & B[10];
  wire pp_2_11 = A[2] & B[11];
  wire pp_3_0 = A[3] & B[0];
  wire pp_3_1 = A[3] & B[1];
  wire pp_3_2 = A[3] & B[2];
  wire pp_3_3 = A[3] & B[3];
  wire pp_3_4 = A[3] & B[4];
  wire pp_3_5 = A[3] & B[5];
  wire pp_3_6 = A[3] & B[6];
  wire pp_3_7 = A[3] & B[7];
  wire pp_3_8 = A[3] & B[8];
  wire pp_3_9 = A[3] & B[9];
  wire pp_3_10 = A[3] & B[10];
  wire pp_3_11 = A[3] & B[11];
  wire pp_4_0 = A[4] & B[0];
  wire pp_4_1 = A[4] & B[1];
  wire pp_4_2 = A[4] & B[2];
  wire pp_4_3 = A[4] & B[3];
  wire pp_4_4 = A[4] & B[4];
  wire pp_4_5 = A[4] & B[5];
  wire pp_4_6 = A[4] & B[6];
  wire pp_4_7 = A[4] & B[7];
  wire pp_4_8 = A[4] & B[8];
  wire pp_4_9 = A[4] & B[9];
  wire pp_4_10 = A[4] & B[10];
  wire pp_4_11 = A[4] & B[11];
  wire pp_5_0 = A[5] & B[0];
  wire pp_5_1 = A[5] & B[1];
  wire pp_5_2 = A[5] & B[2];
  wire pp_5_3 = A[5] & B[3];
  wire pp_5_4 = A[5] & B[4];
  wire pp_5_5 = A[5] & B[5];
  wire pp_5_6 = A[5] & B[6];
  wire pp_5_7 = A[5] & B[7];
  wire pp_5_8 = A[5] & B[8];
  wire pp_5_9 = A[5] & B[9];
  wire pp_5_10 = A[5] & B[10];
  wire pp_5_11 = A[5] & B[11];
  wire pp_6_0 = A[6] & B[0];
  wire pp_6_1 = A[6] & B[1];
  wire pp_6_2 = A[6] & B[2];
  wire pp_6_3 = A[6] & B[3];
  wire pp_6_4 = A[6] & B[4];
  wire pp_6_5 = A[6] & B[5];
  wire pp_6_6 = A[6] & B[6];
  wire pp_6_7 = A[6] & B[7];
  wire pp_6_8 = A[6] & B[8];
  wire pp_6_9 = A[6] & B[9];
  wire pp_6_10 = A[6] & B[10];
  wire pp_6_11 = A[6] & B[11];
  wire pp_7_0 = A[7] & B[0];
  wire pp_7_1 = A[7] & B[1];
  wire pp_7_2 = A[7] & B[2];
  wire pp_7_3 = A[7] & B[3];
  wire pp_7_4 = A[7] & B[4];
  wire pp_7_5 = A[7] & B[5];
  wire pp_7_6 = A[7] & B[6];
  wire pp_7_7 = A[7] & B[7];
  wire pp_7_8 = A[7] & B[8];
  wire pp_7_9 = A[7] & B[9];
  wire pp_7_10 = A[7] & B[10];
  wire pp_7_11 = A[7] & B[11];
  wire pp_8_0 = A[8] & B[0];
  wire pp_8_1 = A[8] & B[1];
  wire pp_8_2 = A[8] & B[2];
  wire pp_8_3 = A[8] & B[3];
  wire pp_8_4 = A[8] & B[4];
  wire pp_8_5 = A[8] & B[5];
  wire pp_8_6 = A[8] & B[6];
  wire pp_8_7 = A[8] & B[7];
  wire pp_8_8 = A[8] & B[8];
  wire pp_8_9 = A[8] & B[9];
  wire pp_8_10 = A[8] & B[10];
  wire pp_8_11 = A[8] & B[11];
  wire pp_9_0 = A[9] & B[0];
  wire pp_9_1 = A[9] & B[1];
  wire pp_9_2 = A[9] & B[2];
  wire pp_9_3 = A[9] & B[3];
  wire pp_9_4 = A[9] & B[4];
  wire pp_9_5 = A[9] & B[5];
  wire pp_9_6 = A[9] & B[6];
  wire pp_9_7 = A[9] & B[7];
  wire pp_9_8 = A[9] & B[8];
  wire pp_9_9 = A[9] & B[9];
  wire pp_9_10 = A[9] & B[10];
  wire pp_9_11 = A[9] & B[11];
  wire pp_10_0 = A[10] & B[0];
  wire pp_10_1 = A[10] & B[1];
  wire pp_10_2 = A[10] & B[2];
  wire pp_10_3 = A[10] & B[3];
  wire pp_10_4 = A[10] & B[4];
  wire pp_10_5 = A[10] & B[5];
  wire pp_10_6 = A[10] & B[6];
  wire pp_10_7 = A[10] & B[7];
  wire pp_10_8 = A[10] & B[8];
  wire pp_10_9 = A[10] & B[9];
  wire pp_10_10 = A[10] & B[10];
  wire pp_10_11 = A[10] & B[11];
  wire pp_11_0 = A[11] & B[0];
  wire pp_11_1 = A[11] & B[1];
  wire pp_11_2 = A[11] & B[2];
  wire pp_11_3 = A[11] & B[3];
  wire pp_11_4 = A[11] & B[4];
  wire pp_11_5 = A[11] & B[5];
  wire pp_11_6 = A[11] & B[6];
  wire pp_11_7 = A[11] & B[7];
  wire pp_11_8 = A[11] & B[8];
  wire pp_11_9 = A[11] & B[9];
  wire pp_11_10 = A[11] & B[10];
  wire pp_11_11 = A[11] & B[11];
  wire n144;
  wire n145;
  wire n146;
  wire n147;
  wire n148;
  wire n149;
  wire n150;
  wire n151;
  wire n152;
  wire n153;
  wire n154;
  wire n155;
  wire n156;
  wire n157;
  wire n158;
  wire n159;
  wire n160;
  wire n161;
  wire n162;
  wire n163;
  wire n164;
  wire n165;
  wire n166;
  wire n167;
  wire n168;
  wire n169;
  wire n170;
  wire n171;
  wire n172;
  wire n173;
  wire n174;
  wire n175;
  wire n176;
  wire n177;
  wire n178;
  wire n179;
  wire n180;
  wire n181;
  wire n182;
  wire n183;
  wire n184;
  wire n185;
  wire n186;
  wire n187;
  wire n188;
  wire n189;
  wire n190;
  wire n191;
  wire n192;
  wire n193;
  wire n194;
  wire n195;
  wire n196;
  wire n197;
  wire n198;
  wire n199;
  wire n200;
  wire n201;
  wire n202;
  wire n203;
  wire n204;
  wire n205;
  wire n206;
  wire n207;
  wire n208;
  wire n209;
  wire n210;
  wire n211;
  wire n212;
  wire n213;
  wire n214;
  wire n215;
  wire n216;
  wire n217;
  wire n218;
  wire n219;
  wire n220;
  wire n221;
  wire n222;
  wire n223;
  wire n224;
  wire n225;
  wire n226;
  wire n227;
  wire n228;
  wire n229;
  wire n230;
  wire n231;
  wire n232;
  wire n233;
  wire n234;
  wire n235;
  wire n236;
  wire n237;
  wire n238;
  wire n239;
  wire n240;
  wire n241;
  wire n242;
  wire n243;
  wire n244;
  wire n245;
  wire n246;
  wire n247;
  wire n248;
  wire n249;
  wire n250;
  wire n251;
  wire n252;
  wire n253;
  wire n254;
  wire n255;
  wire n256;
  wire n257;
  wire n258;
  wire n259;
  wire n260;
  wire n261;
  wire n262;
  wire n263;
  wire n264;
  wire n265;
  wire n266;
  wire n267;
  wire n268;
  wire n269;
  wire n270;
  wire n271;
  wire n272;
  wire n273;
  wire n274;
  wire n275;
  wire n276;
  wire n277;
  wire n278;
  wire n279;
  wire n280;
  wire n281;
  wire n282;
  wire n283;
  cell_AP42_Ranjbar3 u0(pp_0_4, pp_1_3, pp_2_2, pp_3_1, n144, n145);
  cell_AP42_Ranjbar3 u1(pp_0_5, pp_1_4, pp_2_3, pp_3_2, n146, n147);
  cell_AP42_Ranjbar3 u2(pp_4_1, pp_5_0, n145, n146, n148, n149);
  cell_AP42_Ranjbar3 u3(pp_0_6, pp_1_5, pp_2_4, pp_3_3, n150, n151);
  cell_AP42_Ranjbar3 u4(pp_4_2, pp_5_1, pp_6_0, n147, n152, n153);
  cell_EX3_2 u5(n150, n149, n152, n154, n155);
  cell_AP42_Ranjbar3 u6(pp_0_7, pp_1_6, pp_2_5, pp_3_4, n156, n157);
  cell_AP42_Ranjbar3 u7(pp_4_3, pp_5_2, pp_6_1, pp_7_0, n158, n159);
  cell_AP42_Ranjbar3 u8(n151, n156, n158, n153, n160, n161);
  cell_AP42_Ranjbar3 u9(pp_0_8, pp_1_7, pp_2_6, pp_3_5, n162, n163);
  cell_AP42_Ranjbar3 u10(pp_4_4, pp_5_3, pp_6_2, pp_7_1, n164, n165);
  cell_AP42_Ranjbar3 u11(pp_8_0, n157, n159, n162, n166, n167);
  cell_EX3_2 u12(n164, n166, n161, n168, n169);
  cell_AP42_Ranjbar3 u13(pp_0_9, pp_1_8, pp_2_7, pp_3_6, n170, n171);
  cell_AP42_Ranjbar3 u14(pp_4_5, pp_5_4, pp_6_3, pp_7_2, n172, n173);
  cell_AP42_Ranjbar3 u15(pp_8_1, pp_9_0, n163, n165, n174, n175);
  cell_AP42_Ranjbar3 u16(n170, n172, n167, n174, n176, n177);
  cell_AP42_Ranjbar3 u17(pp_0_10, pp_1_9, pp_2_8, pp_3_7, n178, n179);
  cell_AP42_Ranjbar3 u18(pp_4_6, pp_5_5, pp_6_4, pp_7_3, n180, n181);
  cell_AP42_Ranjbar3 u19(pp_8_2, pp_9_1, pp_10_0, n171, n182, n183);
  cell_AP42_Ranjbar3 u20(n173, n178, n180, n175, n184, n185);
  cell_EX3_2 u21(n182, n177, n184, n186, n187);
  cell_AP42_Ranjbar3 u22(pp_0_11, pp_1_10, pp_2_9, pp_3_8, n188, n189);
  cell_AP42_Ranjbar3 u23(pp_4_7, pp_5_6, pp_6_5, pp_7_4, n190, n191);
  cell_AP42_Ranjbar3 u24(pp_8_3, pp_9_2, pp_10_1, pp_11_0, n192, n193);
  cell_AP42_Ranjbar3 u25(n179, n181, n188, n190, n194, n195);
  cell_AP42_Ranjbar3 u26(n192, n183, n194, n185, n196, n197);
  cell_AP42_Ranjbar3 u27(pp_1_11, pp_2_10, pp_3_9, pp_4_8, n198, n199);
  cell_AP42_Ranjbar3 u28(pp_5_7, pp_6_6, pp_7_5, pp_8_4, n200, n201);
  cell_AP42_Ranjbar3 u29(pp_9_3, pp_10_2, pp_11_1, n189, n202, n203);
  cell_AP42_Ranjbar3 u30(n191, n193, n198, n200, n204, n205);
  cell_AP42_Ranjbar3 u31(n195, n202, n204, n197, n206, n207);
  cell_AP42_Ranjbar3 u32(pp_2_11, pp_3_10, pp_4_9, pp_5_8, n208, n209);
  cell_AP42_Ranjbar3 u33(pp_6_7, pp_7_6, pp_8_5, pp_9_4, n210, n211);
  cell_AP42_Ranjbar3 u34(pp_10_3, pp_11_2, n199, n201, n212, n213);
  cell_AP42_Ranjbar3 u35(n208, n210, n203, n205, n214, n215);
  cell_EX3_2 u36(n212, n214, n207, n216, n217);
  cell_EX3_2 u37(pp_3_11, pp_4_10, pp_5_9, n218, n219);
  cell_EX3_2 u38(pp_6_8, pp_7_7, pp_8_6, n220, n221);
  cell_EX3_2 u39(pp_9_5, pp_10_4, pp_11_3, n222, n223);
  cell_EX3_2 u40(n218, n220, n222, n224, n225);
  cell_EX3_2 u41(n209, n211, n224, n226, n227);
  cell_EX3_2 u42(n213, n226, n215, n228, n229);
  cell_EX3_2 u43(pp_4_11, pp_5_10, pp_6_9, n230, n231);
  cell_EX3_2 u44(pp_7_8, pp_8_7, pp_9_6, n232, n233);
  cell_EX3_2 u45(pp_10_5, pp_11_4, n219, n234, n235);
  cell_EX3_2 u46(n221, n223, n230, n236, n237);
  cell_EX3_2 u47(n232, n225, n234, n238, n239);
  cell_EX3_2 u48(n236, n227, n238, n240, n241);
  cell_EX3_2 u49(pp_5_11, pp_6_10, pp_7_9, n242, n243);
  cell_EX3_2 u50(pp_8_8, pp_9_7, pp_10_6, n244, n245);
  cell_EX3_2 u51(pp_11_5, n231, n233, n246, n247);
  cell_EX3_2 u52(n242, n244, n235, n248, n249);
  cell_EX3_2 u53(n237, n246, n239, n250, n251);
  cell_EX3_2 u54(n248, n241, n250, n252, n253);
  cell_EX3_2 u55(pp_6_11, pp_7_10, pp_8_9, n254, n255);
  cell_EX3_2 u56(pp_9_8, pp_10_7, pp_11_6, n256, n257);
  cell_EX3_2 u57(n243, n245, n254, n258, n259);
  cell_EX3_2 u58(n256, n247, n258, n260, n261);
  cell_EX3_2 u59(n249, n260, n251, n262, n263);
  cell_EX3_2 u60(pp_7_11, pp_8_10, pp_9_9, n264, n265);
  cell_EX3_2 u61(pp_10_8, pp_11_7, n255, n266, n267);
  cell_EX3_2 u62(n257, n264, n259, n268, n269);
  cell_EX3_2 u63(n266, n261, n268, n270, n271);
  cell_EX3_2 u64(pp_8_11, pp_9_10, pp_10_9, n272, n273);
  cell_EX3_2 u65(pp_11_8, n265, n272, n274, n275);
  cell_EX3_2 u66(n267, n274, n269, n276, n277);
  cell_EX3_2 u67(pp_9_11, pp_10_10, pp_11_9, n278, n279);
  cell_EX3_2 u68(n273, n278, n275, n280, n281);
  cell_EX3_2 u69(pp_10_11, pp_11_10, n279, n282, n283);
  wire [23:0] row0 = {1'b0, pp_11_11, n282, n280, n271, n270, n253, n252, n240, n228, n216, n206, n187, n186, n176, n168, n155, n154, n148, pp_4_0, 1'b0, 1'b0, pp_0_1, pp_0_0};
  wire [23:0] row1 = {1'b0, n283, n281, n277, n276, n263, n262, 1'b0, n229, n217, 1'b0, 1'b0, n196, 1'b0, n169, 1'b0, n160, 1'b0, 1'b0, n144, 1'b0, 1'b0, pp_1_0, 1'b0};
  assign P = row0 + row1 + 24'd0;
endmodule