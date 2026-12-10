#!/bin/bash
# K PLAYER 1.0.0 - dArkOS / Debian 13 ARM64 / PortMaster
script_dir="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)" || exit 1
GAMEDIR="$script_dir/kplayer"
cd "$GAMEDIR" || exit 1
exec > "$GAMEDIR/log.txt" 2>&1
printf 'K PLAYER nativo 1.0.0\n'
XDG_DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
controlfolder=""
for candidate in /opt/system/Tools/PortMaster /opt/tools/PortMaster "$XDG_DATA_HOME/PortMaster" "$script_dir/PortMaster" /roms/ports/PortMaster; do
    if [ -f "$candidate/control.txt" ]; then controlfolder="$candidate"; break; fi
done
if [ -z "$controlfolder" ]; then
    printf 'PortMaster/control.txt nao encontrado.\n'; exit 1
fi
source "$controlfolder/control.txt"
if [ -n "${CFW_NAME:-}" ] && [ -f "$controlfolder/mod_${CFW_NAME}.txt" ]; then
    source "$controlfolder/mod_${CFW_NAME}.txt"
fi
# Deteccao automatica de Arch R
IS_ARCHR=0
case "${CFW_NAME:-}" in
    [Aa]rch[Rr]*|[Aa]rch-[Rr]*) IS_ARCHR=1 ;;
esac
if [ "$IS_ARCHR" -eq 0 ] && [ -r /etc/os-release ]; then
    if grep -qiE '^(ID|NAME|PRETTY_NAME)=.*arch[ -]?r([^a-z0-9]|$)' /etc/os-release 2>/dev/null; then
        IS_ARCHR=1
    fi
fi
if [ "$IS_ARCHR" -eq 0 ] && { [ -x /usr/bin/archr-launcher ] || command -v archr-launcher >/dev/null 2>&1; }; then
    IS_ARCHR=1
fi
if [ "$IS_ARCHR" -eq 1 ]; then
    export KPLAYER_CFW="archr"
    if [ -z "${XDG_RUNTIME_DIR:-}" ] && [ -d /var/run/0-runtime-dir ]; then
        export XDG_RUNTIME_DIR="/var/run/0-runtime-dir"
    fi
fi
get_controls
if [ -n "${sdl_controllerconfig:-}" ]; then export SDL_GAMECONTROLLERCONFIG="$sdl_controllerconfig"; fi
if [ -n "${DISPLAY_WIDTH:-}" ]; then export KPLAYER_DISPLAY_W="$DISPLAY_WIDTH"; fi
if [ -n "${DISPLAY_HEIGHT:-}" ]; then export KPLAYER_DISPLAY_H="$DISPLAY_HEIGHT"; fi
if [ -z "${GPTOKEYB:-}" ]; then printf 'GPTOKEYB nao foi definido pelo PortMaster.\n'; exit 1; fi
# Motor VLC recompilado para este port; prioriza plugins do SO no dArkOS e bundle proprio no Arch R.
unset PYTHON_VLC_LIB_PATH
export LD_LIBRARY_PATH="$GAMEDIR/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
if [ -d /usr/lib/compat ]; then export LD_LIBRARY_PATH="$LD_LIBRARY_PATH:/usr/lib/compat"; fi
kp_vlc_plugins=""
if [ "$IS_ARCHR" -eq 1 ]; then
    for vdir in "$GAMEDIR/lib/vlc/plugins" /usr/lib/vlc/plugins /usr/lib/aarch64-linux-gnu/vlc/plugins; do
        if [ -d "$vdir" ]; then kp_vlc_plugins="$vdir"; break; fi
    done
    [ -z "$kp_vlc_plugins" ] && kp_vlc_plugins="$GAMEDIR/lib/vlc/plugins"
else
    for vdir in /usr/lib/aarch64-linux-gnu/vlc/plugins "$GAMEDIR/lib/vlc/plugins" /usr/lib/vlc/plugins; do
        if [ -d "$vdir" ]; then kp_vlc_plugins="$vdir"; break; fi
    done
    [ -z "$kp_vlc_plugins" ] && kp_vlc_plugins="/usr/lib/aarch64-linux-gnu/vlc/plugins"
fi
export VLC_PLUGIN_PATH="$kp_vlc_plugins"
kp_vlc_data=""
for ddir in "$GAMEDIR/share/vlc" /usr/share/vlc; do
    if [ -d "$ddir" ]; then kp_vlc_data="$ddir"; break; fi
done
export VLC_DATA_PATH="${kp_vlc_data:-$GAMEDIR/share/vlc}"
if [ -n "${WAYLAND_DISPLAY:-}" ] && [ -z "${SDL_VIDEODRIVER:-}" ]; then
    export SDL_VIDEODRIVER="wayland"
fi
cleanup() {
    if [ -n "${mapper_pid:-}" ]; then kill "$mapper_pid" 2>/dev/null || true; wait "$mapper_pid" 2>/dev/null || true; fi
    if [ "$IS_ARCHR" -eq 0 ] && command -v systemctl >/dev/null 2>&1; then $ESUDO systemctl restart oga_events 2>/dev/null || true; fi
    if [ -z "${WAYLAND_DISPLAY:-}" ] && [ -w /dev/tty0 ]; then printf '\033c' > /dev/tty0; fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
chmod +x ./kplayer
./kplayer --check || exit 1
$GPTOKEYB "kplayer" -c "$GAMEDIR/kplayer.gptk" &
mapper_pid=$!
./kplayer
result=$?
printf 'K PLAYER finalizado: codigo %s\n' "$result"
exit "$result"
