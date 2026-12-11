#!/bin/bash
# Compila o frontend e o núcleo VLC para ARM64, sem instalar no sistema.
set -euo pipefail
base="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cd "$base"
python3 -m venv .tools
.tools/bin/python -m pip install 'ziglang==0.17.0' 'pkgconf==3.0.7.post0'
py="$base/.tools/bin/python"
mkdir -p work/toolchain output
for tool in cc cxx ar ranlib; do
    case "$tool" in
        cc) args='cc -target aarch64-linux-gnu.2.17 -Wno-date-time';;
        cxx) args='c++ -target aarch64-linux-gnu.2.17 -Wno-date-time';;
        ar) args='ar';;
        ranlib) args='ranlib';;
    esac
    printf '#!/bin/bash\nexec %q -m ziglang %s "$@"\n' "$py" "$args" > "work/toolchain/$tool"
    chmod +x "work/toolchain/$tool"
done
export PATH="$base/.tools/bin:$PATH"
export CC="$base/work/toolchain/cc" CXX="$base/work/toolchain/cxx"
export AR="$base/work/toolchain/ar" RANLIB="$base/work/toolchain/ranlib"
KPLAYER_VLC_RUNTIME_DIR="$base/output" bash tools/build_libvlc_arm64.sh
EXTRA_CFLAGS=""
if [ "${KPLAYER_DISTRO_EDITION:-0}" = "1" ]; then
    EXTRA_CFLAGS="-DKPLAYER_DISTRO_EDITION"
fi
"$py" -m ziglang cc -target aarch64-linux-gnu.2.17 -O2 -std=gnu11 -Wall -Wextra -Werror -s \
    $EXTRA_CFLAGS -I source/include source/kplayer.c -o output/kplayer -ldl -lpthread -lm
"$py" -m ziglang cc -target aarch64-linux-gnu.2.17 -O2 -std=gnu11 -shared -fPIC -Wall -Wextra -Werror -s \
    source/kp_overlay.c -o output/libkp_overlay.so -ldl
printf '\nPronto: copie output/kplayer, output/libkp_overlay.so, output/lib/ e output/share/ (se existir) para a pasta kplayer do port.\n'
