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
  input [15:0] A;
  input [15:0] B;
  output [31:0] P;
  wire pp_2_15 = A[2] & B[15];
  wire pp_3_14 = A[3] & B[14];
  wire pp_3_15 = A[3] & B[15];
  wire pp_4_13 = A[4] & B[13];
  wire pp_4_14 = A[4] & B[14];
  wire pp_4_15 = A[4] & B[15];
  wire pp_5_12 = A[5] & B[12];
  wire pp_5_13 = A[5] & B[13];
  wire pp_5_14 = A[5] & B[14];
  wire pp_5_15 = A[5] & B[15];
  wire pp_6_11 = A[6] & B[11];
  wire pp_6_12 = A[6] & B[12];
  wire pp_6_13 = A[6] & B[13];
  wire pp_6_14 = A[6] & B[14];
  wire pp_6_15 = A[6] & B[15];
  wire pp_7_10 = A[7] & B[10];
  wire pp_7_11 = A[7] & B[11];
  wire pp_7_12 = A[7] & B[12];
  wire pp_7_13 = A[7] & B[13];
  wire pp_7_14 = A[7] & B[14];
  wire pp_7_15 = A[7] & B[15];
  wire pp_8_9 = A[8] & B[9];
  wire pp_8_10 = A[8] & B[10];
  wire pp_8_11 = A[8] & B[11];
  wire pp_8_12 = A[8] & B[12];
  wire pp_8_13 = A[8] & B[13];
  wire pp_8_14 = A[8] & B[14];
  wire pp_8_15 = A[8] & B[15];
  wire pp_9_8 = A[9] & B[8];
  wire pp_9_9 = A[9] & B[9];
  wire pp_9_10 = A[9] & B[10];
  wire pp_9_11 = A[9] & B[11];
  wire pp_9_12 = A[9] & B[12];
  wire pp_9_13 = A[9] & B[13];
  wire pp_9_14 = A[9] & B[14];
  wire pp_9_15 = A[9] & B[15];
  wire pp_10_7 = A[10] & B[7];
  wire pp_10_8 = A[10] & B[8];
  wire pp_10_9 = A[10] & B[9];
  wire pp_10_10 = A[10] & B[10];
  wire pp_10_11 = A[10] & B[11];
  wire pp_10_12 = A[10] & B[12];
  wire pp_10_13 = A[10] & B[13];
  wire pp_10_14 = A[10] & B[14];
  wire pp_10_15 = A[10] & B[15];
  wire pp_11_6 = A[11] & B[6];
  wire pp_11_7 = A[11] & B[7];
  wire pp_11_8 = A[11] & B[8];
  wire pp_11_9 = A[11] & B[9];
  wire pp_11_10 = A[11] & B[10];
  wire pp_11_11 = A[11] & B[11];
  wire pp_11_12 = A[11] & B[12];
  wire pp_11_13 = A[11] & B[13];
  wire pp_11_14 = A[11] & B[14];
  wire pp_11_15 = A[11] & B[15];
  wire pp_12_5 = A[12] & B[5];
  wire pp_12_6 = A[12] & B[6];
  wire pp_12_7 = A[12] & B[7];
  wire pp_12_8 = A[12] & B[8];
  wire pp_12_9 = A[12] & B[9];
  wire pp_12_10 = A[12] & B[10];
  wire pp_12_11 = A[12] & B[11];
  wire pp_12_12 = A[12] & B[12];
  wire pp_12_13 = A[12] & B[13];
  wire pp_12_14 = A[12] & B[14];
  wire pp_12_15 = A[12] & B[15];
  wire pp_13_4 = A[13] & B[4];
  wire pp_13_5 = A[13] & B[5];
  wire pp_13_6 = A[13] & B[6];
  wire pp_13_7 = A[13] & B[7];
  wire pp_13_8 = A[13] & B[8];
  wire pp_13_9 = A[13] & B[9];
  wire pp_13_10 = A[13] & B[10];
  wire pp_13_11 = A[13] & B[11];
  wire pp_13_12 = A[13] & B[12];
  wire pp_13_13 = A[13] & B[13];
  wire pp_13_14 = A[13] & B[14];
  wire pp_13_15 = A[13] & B[15];
  wire pp_14_3 = A[14] & B[3];
  wire pp_14_4 = A[14] & B[4];
  wire pp_14_5 = A[14] & B[5];
  wire pp_14_6 = A[14] & B[6];
  wire pp_14_7 = A[14] & B[7];
  wire pp_14_8 = A[14] & B[8];
  wire pp_14_9 = A[14] & B[9];
  wire pp_14_10 = A[14] & B[10];
  wire pp_14_11 = A[14] & B[11];
  wire pp_14_12 = A[14] & B[12];
  wire pp_14_13 = A[14] & B[13];
  wire pp_14_14 = A[14] & B[14];
  wire pp_14_15 = A[14] & B[15];
  wire pp_15_2 = A[15] & B[2];
  wire pp_15_3 = A[15] & B[3];
  wire pp_15_4 = A[15] & B[4];
  wire pp_15_5 = A[15] & B[5];
  wire pp_15_6 = A[15] & B[6];
  wire pp_15_7 = A[15] & B[7];
  wire pp_15_8 = A[15] & B[8];
  wire pp_15_9 = A[15] & B[9];
  wire pp_15_10 = A[15] & B[10];
  wire pp_15_11 = A[15] & B[11];
  wire pp_15_12 = A[15] & B[12];
  wire pp_15_13 = A[15] & B[13];
  wire pp_15_14 = A[15] & B[14];
  wire pp_15_15 = A[15] & B[15];
  wire n0;
  wire n1;
  wire n2;
  wire n3;
  wire n4;
  wire n5;
  wire n6;
  wire n7;
  wire n8;
  wire n9;
  wire n10;
  wire n11;
  wire n12;
  wire n13;
  wire n14;
  wire n15;
  wire n16;
  wire n17;
  wire n18;
  wire n19;
  wire n20;
  wire n21;
  wire n22;
  wire n23;
  wire n24;
  wire n25;
  wire n26;
  wire n27;
  wire n28;
  wire n29;
  wire n30;
  wire n31;
  wire n32;
  wire n33;
  wire n34;
  wire n35;
  wire n36;
  wire n37;
  wire n38;
  wire n39;
  wire n40;
  wire n41;
  wire n42;
  wire n43;
  wire n44;
  wire n45;
  wire n46;
  wire n47;
  wire n48;
  wire n49;
  wire n50;
  wire n51;
  wire n52;
  wire n53;
  wire n54;
  wire n55;
  wire n56;
  wire n57;
  wire n58;
  wire n59;
  wire n60;
  wire n61;
  wire n62;
  wire n63;
  wire n64;
  wire n65;
  wire n66;
  wire n67;
  wire n68;
  wire n69;
  wire n70;
  wire n71;
  wire n72;
  wire n73;
  wire n74;
  wire n75;
  wire n76;
  wire n77;
  wire n78;
  wire n79;
  wire n80;
  wire n81;
  wire n82;
  wire n83;
  wire n84;
  wire n85;
  wire n86;
  wire n87;
  wire n88;
  wire n89;
  wire n90;
  wire n91;
  wire n92;
  wire n93;
  wire n94;
  wire n95;
  wire n96;
  wire n97;
  wire n98;
  wire n99;
  wire n100;
  wire n101;
  wire n102;
  wire n103;
  wire n104;
  wire n105;
  wire n106;
  wire n107;
  wire n108;
  wire n109;
  wire n110;
  wire n111;
  wire n112;
  wire n113;
  wire n114;
  wire n115;
  wire n116;
  wire n117;
  wire n118;
  wire n119;
  wire n120;
  wire n121;
  wire n122;
  wire n123;
  wire n124;
  wire n125;
  wire n126;
  wire n127;
  wire n128;
  wire n129;
  wire n130;
  wire n131;
  wire n132;
  wire n133;
  wire n134;
  wire n135;
  wire n136;
  wire n137;
  wire n138;
  wire n139;
  wire n140;
  wire n141;
  wire n142;
  wire n143;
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
  cell_EX2_2 u0(pp_2_15, pp_3_14, n0, n1);
  cell_EX2_2 u1(pp_3_15, pp_4_14, n2, n3);
  cell_EX3_2 u2(n0, pp_4_13, pp_5_12, n4, n5);
  cell_EX3_2 u3(pp_6_11, pp_7_10, pp_8_9, n6, n7);
  cell_EX3_2 u4(n1, n2, pp_5_13, n8, n9);
  cell_EX3_2 u5(pp_6_12, pp_7_11, pp_8_10, n10, n11);
  cell_EX3_2 u6(pp_9_9, pp_10_8, pp_11_7, n12, n13);
  cell_EX3_2 u7(n3, pp_4_15, pp_5_14, n14, n15);
  cell_EX3_2 u8(pp_6_13, pp_7_12, pp_8_11, n16, n17);
  cell_EX3_2 u9(pp_9_10, pp_10_9, pp_11_8, n18, n19);
  cell_EX2_2 u10(pp_12_7, pp_13_6, n20, n21);
  cell_EX3_2 u11(pp_5_15, pp_6_14, pp_7_13, n22, n23);
  cell_EX3_2 u12(pp_8_12, pp_9_11, pp_10_10, n24, n25);
  cell_EX3_2 u13(pp_11_9, pp_12_8, pp_13_7, n26, n27);
  cell_EX3_2 u14(pp_6_15, pp_7_14, pp_8_13, n28, n29);
  cell_EX3_2 u15(pp_9_12, pp_10_11, pp_11_10, n30, n31);
  cell_EX3_2 u16(pp_7_15, pp_8_14, pp_9_13, n32, n33);
  cell_EX3_2 u17(n4, n6, pp_9_8, n34, n35);
  cell_EX2_2 u18(pp_10_7, pp_11_6, n36, n37);
  cell_EX3_2 u19(n5, n7, n8, n38, n39);
  cell_EX3_2 u20(n10, n12, pp_12_6, n40, n41);
  cell_EX2_2 u21(pp_13_5, pp_14_4, n42, n43);
  cell_EX3_2 u22(n9, n11, n13, n44, n45);
  cell_EX3_2 u23(n14, n16, n18, n46, n47);
  cell_EX3_2 u24(n20, pp_14_5, pp_15_4, n48, n49);
  cell_EX3_2 u25(n15, n17, n19, n50, n51);
  cell_EX3_2 u26(n21, n22, n24, n52, n53);
  cell_EX3_2 u27(n26, pp_14_6, pp_15_5, n54, n55);
  cell_EX3_2 u28(n23, n25, n27, n56, n57);
  cell_EX3_2 u29(n28, n30, pp_12_9, n58, n59);
  cell_EX3_2 u30(pp_13_8, pp_14_7, pp_15_6, n60, n61);
  cell_EX3_2 u31(n29, n31, n32, n62, n63);
  cell_EX3_2 u32(pp_10_12, pp_11_11, pp_12_10, n64, n65);
  cell_EX3_2 u33(pp_13_9, pp_14_8, pp_15_7, n66, n67);
  cell_EX3_2 u34(n33, pp_8_15, pp_9_14, n68, n69);
  cell_EX3_2 u35(pp_10_13, pp_11_12, pp_12_11, n70, n71);
  cell_EX3_2 u36(pp_13_10, pp_14_9, pp_15_8, n72, n73);
  cell_EX3_2 u37(pp_9_15, pp_10_14, pp_11_13, n74, n75);
  cell_EX3_2 u38(pp_12_12, pp_13_11, pp_14_10, n76, n77);
  cell_EX3_2 u39(pp_10_15, pp_11_14, pp_12_13, n78, n79);
  cell_EX3_2 u40(n34, n36, pp_12_5, n80, n81);
  cell_EX3_2 u41(n35, n37, n38, n82, n83);
  cell_EX2_2 u42(n40, n42, n84, n85);
  cell_EX3_2 u43(n39, n41, n43, n86, n87);
  cell_EX3_2 u44(n44, n46, n48, n88, n89);
  cell_EX3_2 u45(n45, n47, n49, n90, n91);
  cell_EX3_2 u46(n50, n52, n54, n92, n93);
  cell_EX3_2 u47(n51, n53, n55, n94, n95);
  cell_EX3_2 u48(n56, n58, n60, n96, n97);
  cell_EX3_2 u49(n57, n59, n61, n98, n99);
  cell_EX3_2 u50(n62, n64, n66, n100, n101);
  cell_EX3_2 u51(n63, n65, n67, n102, n103);
  cell_EX3_2 u52(n68, n70, n72, n104, n105);
  cell_EX3_2 u53(n69, n71, n73, n106, n107);
  cell_EX3_2 u54(n74, n76, pp_15_9, n108, n109);
  cell_EX3_2 u55(n75, n77, n78, n110, n111);
  cell_EX3_2 u56(pp_13_12, pp_14_11, pp_15_10, n112, n113);
  cell_EX3_2 u57(n79, pp_11_15, pp_12_14, n114, n115);
  cell_EX3_2 u58(pp_13_13, pp_14_12, pp_15_11, n116, n117);
  cell_EX3_2 u59(pp_12_15, pp_13_14, pp_14_13, n118, n119);
  cell_EX2_2 u60(n80, pp_13_4, n120, n121);
  cell_EX3_2 u61(n81, n82, n84, n122, n123);
  cell_EX3_2 u62(n83, n85, n86, n124, n125);
  cell_EX3_2 u63(n87, n89, n90, n126, n127);
  cell_EX3_2 u64(n91, n93, n94, n128, n129);
  cell_EX3_2 u65(n95, n97, n98, n130, n131);
  cell_EX3_2 u66(n99, n101, n102, n132, n133);
  cell_EX3_2 u67(n103, n105, n106, n134, n135);
  cell_EX3_2 u68(n107, n109, n110, n136, n137);
  cell_EX3_2 u69(n111, n113, n114, n138, n139);
  cell_EX3_2 u70(n115, n117, n118, n140, n141);
  cell_EX3_2 u71(n119, pp_13_15, pp_14_14, n142, n143);
  cell_EX2_2 u72(n120, pp_14_3, n144, n145);
  cell_EX3_2 u73(n121, n122, pp_15_3, n146, n147);
  cell_EX3_2 u74(n123, n124, n88, n148, n149);
  cell_EX3_2 u75(n125, n126, n92, n150, n151);
  cell_EX3_2 u76(n127, n128, n96, n152, n153);
  cell_EX3_2 u77(n129, n130, n100, n154, n155);
  cell_EX3_2 u78(n131, n132, n104, n156, n157);
  cell_EX3_2 u79(n133, n134, n108, n158, n159);
  cell_EX3_2 u80(n135, n136, n112, n160, n161);
  cell_EX3_2 u81(n137, n138, n116, n162, n163);
  cell_EX3_2 u82(n139, n140, pp_15_12, n164, n165);
  cell_EX3_2 u83(n141, n142, pp_15_13, n166, n167);
  cell_EX3_2 u84(n143, pp_14_15, pp_15_14, n168, n169);
  wire [31:0] row0 = {1'b0, n169, n167, n165, n163, n161, n159, n157, n155, n153, n151, n149, n147, n145, n144, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0};
  wire [31:0] row1 = {1'b0, pp_15_15, n168, n166, n164, n162, n160, n158, n156, n154, n152, n150, n148, n146, pp_15_2, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0};
  assign P = row0 + row1 + 32'd491544;
endmodule