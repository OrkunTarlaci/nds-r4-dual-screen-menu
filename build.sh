#!/bin/bash
# WSL icinde calisir: bootloader -> load_bin.c -> <ad>.nds
# Kullanim: build.sh [ad] [ek tanimlar]   ornek: build.sh dualDS_test "-DMACRO_AUTOTEST -DMACRO_PERF"
set -e
set -o pipefail
export PATH=/opt/wonderful/bin:/opt/wonderful/toolchain/gcc-arm-none-eabi/bin:/usr/local/bin:/usr/bin:/bin
export BLOCKSDS=/opt/blocksds/core WONDERFUL_TOOLCHAIN=/opt/wonderful
SRC="$(cd "$(dirname "$0")" && pwd)"
NAME="${1:-dualDS}"
export DEFINES="${2:-}"
W="$(mktemp -d /tmp/ndsmenu.XXXXXX)"       # her derleme kendi temiz klasorunde (ayni anda birden cok derleme olabilir)
trap 'rm -rf "$W"' EXIT
cp -r "$SRC/arm7" "$SRC/bootloader" "$SRC/universal" "$SRC/Makefile" "$W/"
mkdir "$W/source"
cp -r "$SRC"/source/*.c "$SRC"/source/*.h "$SRC/source/common" "$W/source/"
cd "$W"
rm -rf build arm7/build bootloader/build
make -C bootloader -f Makefile.blocksds -s
make -C arm7 -s 2>&1 | grep -E "error|warning" || true
# load.bin -> C dizisi (TWiLight'in kendi derledigi yukleyici varsa o kullanilir)
LOADBIN=bootloader/build/load.bin
[ -f bootloader/twl_load.bin ] && LOADBIN=bootloader/twl_load.bin
{
  echo '#include <stddef.h>'
  echo 'const unsigned char load_bin[] __attribute__((aligned(4))) = {'
  od -An -v -tu1 "$LOADBIN" | sed 's/^ *//; s/  */, /g; s/$/,/'
  echo '};'
  echo "const size_t load_bin_size = $(stat -c%s "$LOADBIN");"
} > source/load_bin.c
printf '#pragma once\n#include <stddef.h>\nextern const unsigned char load_bin[];\nextern const size_t load_bin_size;\n' > source/load_bin.h
make -j4 NAME="$NAME" 2>&1 | grep -vE "^  (CC|AS) " | head -80
cp "$NAME.nds" "$SRC/"
ls -la "$SRC/$NAME.nds"
/opt/wonderful/toolchain/gcc-arm-none-eabi/bin/arm-none-eabi-size build/"$NAME".elf | tail -1
