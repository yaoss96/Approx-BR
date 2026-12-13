#!/bin/bash
# Build the authors' OPACT code (github.com/FCHXWH/ApproximateMult) with
# MinGW g++ on Windows: the Gurobi C++ wrapper from its shipped source,
# jsoncpp 1.9.4, and OPACT itself with main.patch (configuration from the
# command line, exact error propagation) and wireConnect.patch (a constructor
# syntax that MSVC accepts and g++ does not).
#
#   OPACT_SRC=<dir with ApproximateMult/ and jsoncpp-1.9.4/> \
#   GUROBI_HOME=C:/gurobi1001/win64 bash build.sh
#
# The OPACT sources are compiled without optimization: built with -O2 the
# program crashed (access violation) on the first configuration we tried.
set -e
B="$(cd "$(dirname "$0")" && pwd)"
O="${OPACT_SRC:?set OPACT_SRC}"
G="${GUROBI_HOME:-C:/gurobi1001/win64}"
mkdir -p "$B/obj/grb" "$B/obj/json" "$B/obj/opact" "$B/bin"
rm -rf "$B/src" && mkdir -p "$B/src"
cp "$O/ApproximateMult/Src/"*.cpp "$O/ApproximateMult/Header/"*.h "$B/src/"
mkdir -p "$B/src/Src" "$B/src/Header"
mv "$B/src/"*.cpp "$B/src/Src/" && mv "$B/src/"*.h "$B/src/Header/"
(cd "$B/src" && sed -i 's/\r$//' Src/*.cpp Header/*.h &&
 patch -p1 < "$B/main.patch" && patch -p1 < "$B/wireConnect.patch")
cd "$B/obj/grb"
for f in Env Model attrprivate Var Constr LinExpr QuadExpr Exception Callback \
         Column SOS QConstr GenConstr TempConstr Batch; do
  g++ -O2 -DWIN64 -I"$G/include" -c "$G/src/cpp/$f.cpp" -o "$f.o"
done
ar rcs "$B/obj/libgurobi_cpp.a" ./*.o
cd "$B/obj/json"
for f in json_reader json_value json_writer; do
  g++ -O2 -I"$O/jsoncpp-1.9.4/include" -c "$O/jsoncpp-1.9.4/src/lib_json/$f.cpp" -o "$f.o"
done
ar rcs "$B/obj/libjsoncpp.a" ./*.o
# headers that MSVC includes implicitly are force-included
cd "$B/obj/opact"
CXX="g++ -O0 -std=c++17 -include cmath -include cstdlib -include sstream -include fstream"
for f in ConnectionOrderOpt Multiplier_Tree_Optimization Simulator WriteJson wireConnect main; do
  $CXX -I"$B/src/Header" -I"$G/include" -I"$O/jsoncpp-1.9.4/include" \
      -c "$B/src/Src/$f.cpp" -o "$f.o"
done
g++ -o "$B/bin/opact.exe" ./*.o -L"$B/obj" -lgurobi_cpp -ljsoncpp \
    -L"$G/bin" -lgurobi100
echo "built $B/bin/opact.exe"
