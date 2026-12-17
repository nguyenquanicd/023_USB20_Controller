# usage: runsim.sh <dir> <tbtop>   -- single job Verilator build and run on the b4e14d2 export
T="C:/Users/PC/AppData/Local/Temp/claude/s/416028263729/scratchpad/tests"; D="$T/$1"; TOP=$2
export PATH="/c/Users/PC/Tools/msys64/ucrt64/bin:/c/Users/PC/Tools/msys64/usr/bin:/c/Tools/oss-cad-suite/bin:/c/Tools/oss-cad-suite/lib:$PATH"; export VERILATOR_ROOT=C:/Tools/oss-cad-suite/share/verilator
R="$T/base/023_USB20_Controller/rtl"; cd "$R"
FL=$(grep -v '^#' filelist.f | grep -v '^//' | grep -v '^\s*$' | grep -v 'm_usb2_top_' | tr '\n' ' ')
rm -rf "$D/obj"
C:/Tools/oss-cad-suite/bin/verilator_bin.exe --binary --timing -Wno-fatal -Wno-lint -Wno-style -j 1 --top-module $TOP --Mdir "$D/obj" \
  -MAKEFLAGS "-j1 PYTHON3=C:/Users/PC/AppData/Local/Programs/Python/Python312/python.exe" -CFLAGS -D_GLIBCXX_USE_CXX11_ABI=0 \
  $FL "$D/$TOP.sv" > "$D/build.log" 2>&1 || { echo BUILD FAIL; grep -m10 '%Error' "$D/build.log"; exit 1; }
"$D/obj/V$TOP.exe" > "$D/sim.log" 2>&1; echo "sim rc=$?"; grep -E '^T[0-9]' "$D/sim.log"
