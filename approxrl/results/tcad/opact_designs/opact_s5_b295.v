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
  wire pp_1_15 = A[1] & B[15];
  wire pp_2_14 = A[2] & B[14];
  wire pp_2_15 = A[2] & B[15];
  wire pp_3_13 = A[3] & B[13];
  wire pp_3_14 = A[3] & B[14];
  wire pp_3_15 = A[3] & B[15];
  wire pp_4_12 = A[4] & B[12];
  wire pp_4_13 = A[4] & B[13];
  wire pp_4_14 = A[4] & B[14];
  wire pp_4_15 = A[4] & B[15];
  wire pp_5_11 = A[5] & B[11];
  wire pp_5_12 = A[5] & B[12];
  wire pp_5_13 = A[5] & B[13];
  wire pp_5_14 = A[5] & B[14];
  wire pp_5_15 = A[5] & B[15];
  wire pp_6_10 = A[6] & B[10];
  wire pp_6_11 = A[6] & B[11];
  wire pp_6_12 = A[6] & B[12];
  wire pp_6_13 = A[6] & B[13];
  wire pp_6_14 = A[6] & B[14];
  wire pp_6_15 = A[6] & B[15];
  wire pp_7_9 = A[7] & B[9];
  wire pp_7_10 = A[7] & B[10];
  wire pp_7_11 = A[7] & B[11];
  wire pp_7_12 = A[7] & B[12];
  wire pp_7_13 = A[7] & B[13];
  wire pp_7_14 = A[7] & B[14];
  wire pp_7_15 = A[7] & B[15];
  wire pp_8_8 = A[8] & B[8];
  wire pp_8_9 = A[8] & B[9];
  wire pp_8_10 = A[8] & B[10];
  wire pp_8_11 = A[8] & B[11];
  wire pp_8_12 = A[8] & B[12];
  wire pp_8_13 = A[8] & B[13];
  wire pp_8_14 = A[8] & B[14];
  wire pp_8_15 = A[8] & B[15];
  wire pp_9_7 = A[9] & B[7];
  wire pp_9_8 = A[9] & B[8];
  wire pp_9_9 = A[9] & B[9];
  wire pp_9_10 = A[9] & B[10];
  wire pp_9_11 = A[9] & B[11];
  wire pp_9_12 = A[9] & B[12];
  wire pp_9_13 = A[9] & B[13];
  wire pp_9_14 = A[9] & B[14];
  wire pp_9_15 = A[9] & B[15];
  wire pp_10_6 = A[10] & B[6];
  wire pp_10_7 = A[10] & B[7];
  wire pp_10_8 = A[10] & B[8];
  wire pp_10_9 = A[10] & B[9];
  wire pp_10_10 = A[10] & B[10];
  wire pp_10_11 = A[10] & B[11];
  wire pp_10_12 = A[10] & B[12];
  wire pp_10_13 = A[10] & B[13];
  wire pp_10_14 = A[10] & B[14];
  wire pp_10_15 = A[10] & B[15];
  wire pp_11_5 = A[11] & B[5];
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
  wire pp_12_4 = A[12] & B[4];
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
  wire pp_13_3 = A[13] & B[3];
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
  wire pp_14_2 = A[14] & B[2];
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
  wire pp_15_1 = A[15] & B[1];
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
  cell_AP42_Ahma u0(pp_1_15, pp_2_14, pp_3_13, pp_4_12, n0, n1);
  cell_A3_4 u1(pp_5_11, pp_6_10, pp_7_9, n2, n3);
  cell_A3_4 u2(pp_8_8, pp_9_7, pp_10_6, n4, n5);
  cell_AP42_Ahma u3(pp_2_15, pp_3_14, pp_4_13, pp_5_12, n6, n7);
  cell_AP42_Ahma u4(pp_6_11, pp_7_10, pp_8_9, pp_9_8, n8, n9);
  cell_AP42_Ahma u5(pp_10_7, pp_11_6, pp_12_5, pp_13_4, n10, n11);
  cell_AP42_D u6(pp_3_15, pp_4_14, pp_5_13, pp_6_12, n12, n13);
  cell_AP42_C u7(pp_7_11, pp_8_10, pp_9_9, pp_10_8, n14, n15);
  cell_AP42_C u8(pp_11_7, pp_12_6, pp_13_5, pp_14_4, n16, n17);
  cell_AP42_C u9(pp_4_15, pp_5_14, pp_6_13, pp_7_12, n18, n19);
  cell_AP42_C u10(pp_8_11, pp_9_10, pp_10_9, pp_11_8, n20, n21);
  cell_EX2_2 u11(pp_12_7, pp_13_6, n22, n23);
  cell_AP42_C u12(pp_5_15, pp_6_14, pp_7_13, pp_8_12, n24, n25);
  cell_AP42_C u13(pp_9_11, pp_10_10, pp_11_9, pp_12_8, n26, n27);
  cell_AP42_C u14(pp_6_15, pp_7_14, pp_8_13, pp_9_12, n28, n29);
  cell_EX3_2 u15(pp_10_11, pp_11_10, pp_12_9, n30, n31);
  cell_EX3_2 u16(pp_13_8, pp_14_7, pp_15_6, n32, n33);
  cell_EX3_2 u17(pp_7_15, pp_8_14, pp_9_13, n34, n35);
  cell_EX3_2 u18(pp_10_12, pp_11_11, pp_12_10, n36, n37);
  cell_EX3_2 u19(pp_13_9, pp_14_8, pp_15_7, n38, n39);
  cell_EX3_2 u20(pp_9_15, pp_10_14, pp_11_13, n40, n41);
  cell_EX3_2 u21(pp_12_12, pp_13_11, pp_14_10, n42, n43);
  cell_EX3_2 u22(pp_12_15, pp_13_14, pp_14_13, n44, n45);
  cell_AP42_Ahma u23(pp_11_5, pp_12_4, pp_13_3, pp_14_2, n46, n47);
  cell_AP42_Ahma u24(pp_15_1, n2, n4, n0, n48, n49);
  cell_AP42_Ahma u25(n3, n5, n1, pp_14_3, n50, n51);
  cell_AP42_Ahma u26(pp_15_2, n6, n8, n10, n52, n53);
  cell_AP42_C u27(n19, pp_13_7, pp_14_6, pp_15_5, n54, n55);
  cell_AP42_C u28(n23, n21, n24, n26, n56, n57);
  cell_AP42_C u29(n25, n27, n30, n32, n58, n59);
  cell_EX3_2 u30(n31, n33, n29, n60, n61);
  cell_EX3_2 u31(n34, n36, n38, n62, n63);
  cell_EX3_2 u32(pp_15_9, n40, n42, n64, n65);
  cell_EX3_2 u33(pp_11_15, pp_12_14, pp_13_13, n66, n67);
  cell_EX3_2 u34(n45, pp_13_15, pp_14_14, n68, n69);
  cell_AP42_Ahma u35(pp_15_3, n7, n9, n11, n70, n71);
  cell_AP42_D u36(n12, n14, n51, n16, n72, n73);
  cell_AP42_C u37(n18, n17, pp_15_4, n15, n74, n75);
  cell_AP42_C u38(n13, pp_14_5, n22, n20, n76, n77);
  cell_AP42_C u39(n55, n57, n28, n58, n78, n79);
  cell_EX3_2 u40(n61, n35, n37, n80, n81);
  cell_EX3_2 u41(n39, pp_8_15, pp_9_14, n82, n83);
  cell_EX3_2 u42(pp_10_13, pp_11_12, pp_12_11, n84, n85);
  cell_EX3_2 u43(pp_13_10, pp_14_9, pp_15_8, n86, n87);
  cell_EX3_2 u44(n41, n43, pp_10_15, n88, n89);
  cell_EX3_2 u45(pp_11_14, pp_12_13, pp_13_12, n90, n91);
  cell_EX3_2 u46(pp_14_11, pp_15_10, n65, n92, n93);
  cell_EX3_2 u47(n69, pp_14_15, pp_15_14, n94, n95);
  cell_EX3_2 u48(n72, n70, n53, n96, n97);
  cell_AP42_C u49(n71, n73, n74, n76, n98, n99);
  cell_AP42_C u50(n75, n77, n54, n56, n100, n101);
  cell_EX3_2 u51(n60, n59, n62, n102, n103);
  cell_EX3_2 u52(n80, n63, n82, n104, n105);
  cell_EX2_2 u53(n81, n83, n106, n107);
  cell_EX3_2 u54(n85, n87, n64, n108, n109);
  cell_EX3_2 u55(n88, n90, n92, n110, n111);
  cell_EX3_2 u56(n89, n91, n93, n112, n113);
  cell_EX3_2 u57(pp_14_12, pp_15_11, n66, n114, n115);
  cell_EX3_2 u58(n67, pp_15_12, n44, n116, n117);
  cell_A3_4 u59(n47, n50, n49, n118, n119);
  cell_EX3_2 u60(n103, n84, n86, n120, n121);
  cell_EX3_2 u61(n106, n105, n108, n122, n123);
  cell_EX3_2 u62(n107, n109, n110, n124, n125);
  cell_EX3_2 u63(n112, n111, n114, n126, n127);
  cell_EX3_2 u64(n113, n115, n116, n128, n129);
  cell_EX3_2 u65(n117, pp_15_13, n68, n130, n131);
  wire [31:0] row0 = {1'b0, n95, n131, n129, n127, n125, n123, n121, n120, n102, n78, n100, n98, n119, n118, n46, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0};
  wire [31:0] row1 = {1'b0, pp_15_15, n94, n130, n128, n126, n124, n122, n104, n79, n101, n99, n97, n96, n52, n48, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0, 1'b0};
  assign P = row0 + row1 + 32'd0;
endmodule