#!/bin/bash
# Script de jogo PortMaster / Arch R
XDG_DATA_HOME=${XDG_DATA_HOME:-$HOME/.local/share}
GAMEDIR="/storage/roms/ports/demo_port"
export SDL_GAMECONTROLLERCONFIG_FILE="$GAMEDIR/gamecontrollerdb.txt"
cd "$GAMEDIR"
./game_arm64 --fullscreen
