#!/bin/bash
# KPlayer ARCH R v0.0.2 - Arch R / Wayland / PipeWire / PortMaster (Beta)
KPLAYER_VERSION="0.0.2"
script_dir="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)" || exit 1
GAMEDIR="$script_dir/kplayer"
cd "$GAMEDIR" || exit 1
exec > "$GAMEDIR/log.txt" 2>&1
printf 'K PLAYER ARCH R v%s (Beta)\n' "$KPLAYER_VERSION"
XDG_DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
controlfolder=""
for candidate in \
    /storage/roms/ports/PortMaster \
    /storage/.config/PortMaster \
    "$XDG_DATA_HOME/PortMaster" \
    "$script_dir/PortMaster" \
    /roms/ports/PortMaster \
    /opt/system/Tools/PortMaster \
    /opt/tools/PortMaster; do
    if [ -f "$candidate/control.txt" ]; then controlfolder="$candidate"; break; fi
done
if [ -z "$controlfolder" ]; then
    printf 'PortMaster/control.txt nao encontrado.\n'; exit 1
fi
source "$controlfolder/control.txt"
if [ -n "${CFW_NAME:-}" ] && [ -f "$controlfolder/mod_${CFW_NAME}.txt" ]; then
    source "$controlfolder/mod_${CFW_NAME}.txt"
elif [ -f "$controlfolder/mod_ArchR.txt" ]; then
    source "$controlfolder/mod_ArchR.txt"
fi
export KPLAYER_CFW="archr"
if [ -z "${XDG_RUNTIME_DIR:-}" ] && [ -d /var/run/0-runtime-dir ]; then
    export XDG_RUNTIME_DIR="/var/run/0-runtime-dir"
fi
get_controls
if [ -n "${sdl_controllerconfig:-}" ]; then export SDL_GAMECONTROLLERCONFIG="$sdl_controllerconfig"; fi
if [ -n "${DISPLAY_WIDTH:-}" ]; then export KPLAYER_DISPLAY_W="$DISPLAY_WIDTH"; fi
if [ -n "${DISPLAY_HEIGHT:-}" ]; then export KPLAYER_DISPLAY_H="$DISPLAY_HEIGHT"; fi
if [ -z "${GPTOKEYB:-}" ]; then printf 'GPTOKEYB nao foi definido pelo PortMaster.\n'; exit 1; fi
unset PYTHON_VLC_LIB_PATH
export LD_LIBRARY_PATH="$GAMEDIR/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
if [ -d /usr/lib/compat ]; then export LD_LIBRARY_PATH="$LD_LIBRARY_PATH:/usr/lib/compat"; fi
kp_vlc_plugins=""
for vdir in "$GAMEDIR/lib/vlc/plugins" /usr/lib/vlc/plugins; do
    if [ -d "$vdir" ]; then kp_vlc_plugins="$vdir"; break; fi
done
[ -z "$kp_vlc_plugins" ] && kp_vlc_plugins="$GAMEDIR/lib/vlc/plugins"
export VLC_PLUGIN_PATH="$kp_vlc_plugins"
kp_vlc_data=""
for ddir in "$GAMEDIR/share/vlc" /usr/share/vlc; do
    if [ -d "$ddir" ]; then kp_vlc_data="$ddir"; break; fi
done
export VLC_DATA_PATH="${kp_vlc_data:-$GAMEDIR/share/vlc}"
kp_aout="amem"
kp_pulse_sock=""
for _ps in "${XDG_RUNTIME_DIR:-}/pulse/native" /var/run/0-runtime-dir/pulse/native /run/user/*/pulse/native; do
    if [ -n "$_ps" ] && [ -S "$_ps" ]; then kp_pulse_sock="$_ps"; break; fi
done
kp_pipewire_sock=""
for _pw in "${XDG_RUNTIME_DIR:-}/pipewire-0" /var/run/0-runtime-dir/pipewire-0 /run/user/*/pipewire-0; do
    if [ -n "$_pw" ] && [ -S "$_pw" ]; then kp_pipewire_sock="$_pw"; break; fi
done
if [ -n "$kp_pulse_sock" ]; then
    export PULSE_SERVER="${PULSE_SERVER:-unix:$kp_pulse_sock}"
    export SDL_AUDIODRIVER="${SDL_AUDIODRIVER:-pulseaudio}"
elif [ -n "$kp_pipewire_sock" ] && [ -z "${SDL_AUDIODRIVER:-}" ]; then
    export PIPEWIRE_RUNTIME_DIR="${PIPEWIRE_RUNTIME_DIR:-$(dirname "$kp_pipewire_sock")}"
fi
if [ -n "$kp_pulse_sock" ] && [ -f "$VLC_PLUGIN_PATH/audio_output/libpulse_plugin.so" ]; then
    kp_aout="pulse"
elif [ -f "$VLC_PLUGIN_PATH/audio_output/libamem_plugin.so" ]; then
    kp_aout="amem"
elif [ -f "$VLC_PLUGIN_PATH/audio_output/libalsa_plugin.so" ]; then
    kp_aout="alsa"
fi
export KPLAYER_AOUT="${KPLAYER_AOUT:-$kp_aout}"
export KPLAYER_BG_AOUT="${KPLAYER_BG_AOUT:-$KPLAYER_AOUT}"
if [ -n "${WAYLAND_DISPLAY:-}" ] && { [ -z "${SDL_VIDEODRIVER:-}" ] || [ "$SDL_VIDEODRIVER" = "kmsdrm" ]; }; then
    export SDL_VIDEODRIVER="wayland"
fi
cleanup() {
    if [ -n "${mapper_pid:-}" ]; then kill "$mapper_pid" 2>/dev/null || true; wait "$mapper_pid" 2>/dev/null || true; fi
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
printf 'K PLAYER ARCH R finalizado: codigo %s\n' "$result"
exit "$result"
