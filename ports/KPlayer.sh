#!/bin/bash
# KPlayer ARCH R v0.0.2 - Arch R / Wayland / PipeWire / PortMaster
KPLAYER_VERSION="0.0.2"
script_dir="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)" || exit 1
GAMEDIR="$script_dir/kplayer"
cd "$GAMEDIR" || exit 1
exec 3>&2
exec > "$GAMEDIR/log.txt" 2>&1
printf 'K PLAYER ARCH R v%s\n' "$KPLAYER_VERSION"
# Remove atalhos versionados antigos (KPlayer v*.sh) caso KPlayer.sh esteja ativo
if [ "$(basename -- "$0")" = "KPlayer.sh" ] && [ -f "$script_dir/KPlayer.sh" ]; then
    for old_sh in "$script_dir"/KPlayer\ v*.sh; do
        [ -f "$old_sh" ] && rm -f "$old_sh" 2>/dev/null || true
    done
fi
XDG_DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
controlfolder=""
for candidate in \
    /storage/roms/ports/PortMaster \
    /storage/.config/PortMaster \
    "$XDG_DATA_HOME/PortMaster" \
    "$HOME/.config/PortMaster" \
    "$script_dir/PortMaster" \
    /roms/ports/PortMaster \
    /roms2/ports/PortMaster \
    /opt/system/Tools/PortMaster \
    /opt/tools/PortMaster; do
    if [ -f "$candidate/control.txt" ]; then controlfolder="$candidate"; break; fi
done
if [ -z "$controlfolder" ]; then
    printf 'PortMaster/control.txt nao encontrado.\n' | tee /dev/fd/3 2>/dev/null || printf 'PortMaster/control.txt nao encontrado.\n'
    exit 1
fi
source "$controlfolder/control.txt"
if [ -n "${CFW_NAME:-}" ] && [ -f "$controlfolder/mod_${CFW_NAME}.txt" ]; then
    source "$controlfolder/mod_${CFW_NAME}.txt"
elif [ -z "${CFW_NAME:-}" ] && [ -f "$controlfolder/mod_ArchR.txt" ]; then
    source "$controlfolder/mod_ArchR.txt"
fi

if [ -z "${XDG_RUNTIME_DIR:-}" ] && [ -d /var/run/0-runtime-dir ]; then
    export XDG_RUNTIME_DIR="/var/run/0-runtime-dir"
fi
export KPLAYER_CFW="archr"
if [ -n "${CFW_NAME:-}" ]; then export KPLAYER_CFW="$CFW_NAME"; fi
printf 'Sistema: %s (PortMaster)\n' "$KPLAYER_CFW"

get_controls
if [ -n "${sdl_controllerconfig:-}" ]; then export SDL_GAMECONTROLLERCONFIG="$sdl_controllerconfig"; fi
if [ -n "${DISPLAY_WIDTH:-}" ]; then export KPLAYER_DISPLAY_W="$DISPLAY_WIDTH"; fi
if [ -n "${DISPLAY_HEIGHT:-}" ]; then export KPLAYER_DISPLAY_H="$DISPLAY_HEIGHT"; fi
if [ -n "${DEVICE_NAME:-}" ]; then export KPLAYER_DEVICE="$DEVICE_NAME"; fi
if [ -z "${GPTOKEYB:-}" ]; then
    for _gk in "$controlfolder/gptokeyb" "$controlfolder/gptokeyb2" /usr/bin/gptokeyb; do
        if [ -x "$_gk" ]; then GPTOKEYB="$_gk"; break; fi
    done
fi
if [ -z "${GPTOKEYB:-}" ]; then
    printf 'Aviso: GPTOKEYB nao foi definido pelo PortMaster; continuando sem remapeamento.\n'
fi

# Motor VLC recompilado para KPlayer ARCH R ou VLC do sistema Arch R se possuir codecs adicionais.
unset PYTHON_VLC_LIB_PATH
export KPLAYER_GAMEDIR="$GAMEDIR"
export KPLAYER_ORIG_LD_LIBRARY_PATH="${LD_LIBRARY_PATH:-}"
export KPLAYER_DISABLE_OVERLAY="1"

kp_vlc_plugins="$GAMEDIR/lib/vlc/plugins"
kp_vlc_data="$GAMEDIR/share/vlc"
kp_ld_path="$GAMEDIR/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
kp_prefer_sys=0
unset KPLAYER_SYSTEM_VLC_LIBDIR

# A biblioteca e os plugins precisam vir da mesma instalação do VLC.
# O bundle mínimo pode não oferecer TLS ou os codecs das rádios.
for kp_sys_plugins in /usr/lib/vlc/plugins /usr/lib/aarch64-linux-gnu/vlc/plugins; do
    kp_sys_lib="${kp_sys_plugins%/vlc/plugins}"
    [ -f "$kp_sys_lib/libvlc.so.5" ] && [ -f "$kp_sys_lib/libvlccore.so.9" ] || continue
    [ -f "$kp_sys_plugins/access/libfilesystem_plugin.so" ] || continue
    [ -f "$kp_sys_plugins/video_output/libvmem_plugin.so" ] || continue
    if [[ "${KPLAYER_CFW,,}" != *darkos* ]]; then
        [ -f "$kp_sys_plugins/codec/libavcodec_plugin.so" ] &&
        [ -f "$kp_sys_plugins/misc/libgnutls_plugin.so" ] || continue
        if [ -f "$kp_vlc_plugins/codec/libavcodec_plugin.so" ] &&
           [ -f "$kp_vlc_plugins/misc/libgnutls_plugin.so" ]; then
            break
        fi
    fi
    kp_vlc_plugins="$kp_sys_plugins"
    kp_vlc_data="/usr/share/vlc"
    kp_ld_path="$kp_sys_lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
    kp_prefer_sys=1
    export KPLAYER_SYSTEM_VLC_LIBDIR="$kp_sys_lib"
    break
done
if [ -d /usr/lib/compat ]; then
    case ":$kp_ld_path:" in
        *:/usr/lib/compat:*) ;;
        *) kp_ld_path="$kp_ld_path:/usr/lib/compat" ;;
    esac
fi
export LD_LIBRARY_PATH="$kp_ld_path"
export KPLAYER_PREFER_SYSTEM_VLC="$kp_prefer_sys"
export VLC_PLUGIN_PATH="$kp_vlc_plugins"
export VLC_DATA_PATH="$kp_vlc_data"
if [ ! -d "$VLC_PLUGIN_PATH" ]; then
    printf 'Aviso: plugins do VLC ausentes em %s\n' "$VLC_PLUGIN_PATH"
fi

# Backend de audio: PipeWire nativo / PulseAudio compat ou ponte SDL2 amem (sem depender de libalsa_plugin).
kp_aout="amem"
kp_pulse_sock=""
for _ps in \
    "${XDG_RUNTIME_DIR:-}/pulse/native" \
    /var/run/0-runtime-dir/pulse/native \
    /run/user/*/pulse/native; do
    if [ -n "$_ps" ] && [ -S "$_ps" ]; then
        kp_pulse_sock="$_ps"
        break
    fi
done
kp_pipewire_sock=""
for _pw in \
    "${XDG_RUNTIME_DIR:-}/pipewire-0" \
    /var/run/0-runtime-dir/pipewire-0 \
    /run/user/*/pipewire-0; do
    if [ -n "$_pw" ] && [ -S "$_pw" ]; then
        kp_pipewire_sock="$_pw"
        break
    fi
done
if [ -n "$kp_pulse_sock" ]; then
    if [ -z "${PULSE_SERVER:-}" ]; then
        export PULSE_SERVER="unix:$kp_pulse_sock"
    fi
    if [ -z "${SDL_AUDIODRIVER:-}" ]; then
        export SDL_AUDIODRIVER="pulseaudio"
    fi
elif [ -n "$kp_pipewire_sock" ] && [ -z "${SDL_AUDIODRIVER:-}" ]; then
    export PIPEWIRE_RUNTIME_DIR="${PIPEWIRE_RUNTIME_DIR:-$(dirname "$kp_pipewire_sock")}"
fi
if [ -n "$kp_pulse_sock" ] && [ -f "$VLC_PLUGIN_PATH/audio_output/libpulse_plugin.so" ]; then
    kp_aout="pulse"
elif [ -f "$VLC_PLUGIN_PATH/audio_output/libamem_plugin.so" ]; then
    kp_aout="amem"
elif [ -f "$VLC_PLUGIN_PATH/audio_output/libalsa_plugin.so" ]; then
    kp_aout="alsa"
elif [ -f "$VLC_PLUGIN_PATH/audio_output/libpulse_plugin.so" ]; then
    kp_aout="pulse"
fi
export KPLAYER_AOUT="${KPLAYER_AOUT:-$kp_aout}"
export KPLAYER_BG_AOUT="${KPLAYER_BG_AOUT:-$KPLAYER_AOUT}"

# SDL2 em Wayland (sway no Arch R): nunca forcar kmsdrm; usar wayland quando WAYLAND_DISPLAY existir.
if [ -n "${WAYLAND_DISPLAY:-}" ] && { [ -z "${SDL_VIDEODRIVER:-}" ] || [ "$SDL_VIDEODRIVER" = "kmsdrm" ]; }; then
    export SDL_VIDEODRIVER="wayland"
fi
printf 'Ambiente: CFW=%s WAYLAND=%s SDL_VIDEO=%s SDL_AUDIO=%s AOUT=%s VLC_PLUGINS=%s\n' \
    "${KPLAYER_CFW:-archr}" "${WAYLAND_DISPLAY:-none}" "${SDL_VIDEODRIVER:-auto}" \
    "${SDL_AUDIODRIVER:-auto}" "$KPLAYER_AOUT" "$VLC_PLUGIN_PATH"

MAIN_LOCK="/dev/shm/kplayer-main.lock"
printf '%s\n' "$$" > "$MAIN_LOCK" 2>/dev/null || true
start_mapper() {
    if [ -n "${GPTOKEYB:-}" ]; then
        $GPTOKEYB "kplayer" -c "$GAMEDIR/kplayer.gptk" &
        mapper_pid=$!
    fi
}
stop_mapper() {
    if [ -n "${mapper_pid:-}" ]; then
        kill "$mapper_pid" 2>/dev/null || true
        wait "$mapper_pid" 2>/dev/null || true
        mapper_pid=""
    fi
}
cleanup() {
    rm -f "$MAIN_LOCK" 2>/dev/null || true
    stop_mapper
    if declare -f pm_finish >/dev/null 2>&1; then
        pm_finish 2>/dev/null || true
    fi
    if [ -z "${WAYLAND_DISPLAY:-}" ] && [ -w /dev/tty0 ]; then
        printf '\033c' > /dev/tty0
    fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
chmod +x ./kplayer ./updater.py ./iptv_fetch.py ./football_fetch.py ./weather_fetch.py ./news_fetch.py ./file_ops.py ./bg_audio.py ./system_inject.py ./pdf_ops.py ./wifi_transfer.py ./system_tools.py ./7zzs 2>/dev/null || true
if ! ./kplayer --check; then
    printf 'Falha na verificacao ./kplayer --check (consulte %s/log.txt)\n' "$GAMEDIR" >&3 2>/dev/null || true
    exit 1
fi
start_mapper
if declare -f pm_platform_helper >/dev/null 2>&1; then
    pm_platform_helper "$GAMEDIR/kplayer" || true
fi
while true; do
    chmod +x ./kplayer ./updater.py ./iptv_fetch.py ./football_fetch.py ./weather_fetch.py ./news_fetch.py ./file_ops.py ./bg_audio.py ./system_inject.py ./pdf_ops.py ./wifi_transfer.py ./system_tools.py ./7zzs 2>/dev/null || true
    printf '%s\n' "$$" > "$MAIN_LOCK" 2>/dev/null || true
    ./kplayer
    result=$?
    if [ "$result" -eq 42 ]; then
        printf 'K PLAYER ARCH R atualizado com sucesso — reiniciando automaticamente...\n'
        stop_mapper
        trap - EXIT
        sleep 1
        if [ -f "$script_dir/KPlayer.sh" ]; then
            exec bash "$script_dir/KPlayer.sh"
        fi
        trap cleanup EXIT
        start_mapper
        if declare -f pm_platform_helper >/dev/null 2>&1; then
            pm_platform_helper "$GAMEDIR/kplayer" || true
        fi
        continue
    fi
    if [ "$result" -eq 43 ] && [ -f "$GAMEDIR/.bg-launch.json" ]; then
        printf 'K PLAYER iniciando port com Mini-Player nativo e retorno automatico...\n'
        stop_mapper
        python3 "$GAMEDIR/bg_audio.py" run "$GAMEDIR/.bg-launch.json" || true
        rm -f "$GAMEDIR/.bg-launch.json" 2>/dev/null || true
        start_mapper
        if declare -f pm_platform_helper >/dev/null 2>&1; then
            pm_platform_helper "$GAMEDIR/kplayer" || true
        fi
        continue
    fi
    break
done
printf 'K PLAYER ARCH R finalizado: codigo %s\n' "$result"
if [ "$result" -ne 0 ]; then
    tail -n 20 "$GAMEDIR/log.txt" >&3 2>/dev/null || true
fi
exit "$result"
