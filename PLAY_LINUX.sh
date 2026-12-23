#!/bin/sh
# Karthmoor: The Last Flame. Double click, or in a terminal: ./PLAY_LINUX.sh
cd "$(dirname "$(readlink -f "$0")")/game" || exit 1
if ! python3 -c 'import pygame' 2>/dev/null; then
    m="pygame is missing. On Ubuntu, Mint or Debian, install it with: sudo apt install python3-pygame"
    echo "$m"
    zenity --error --width=420 --text="$m" 2>/dev/null || xmessage "$m" 2>/dev/null
    exit 1
fi
exec python3 main.py
