#!/bin/bash
set -eu
cd "$(dirname "$0")"
"${CC:-i686-w64-mingw32-gcc}" -std=c11 -O2 -Wall -Wextra -Werror -shared -static-libgcc -s -Wl,--no-insert-timestamp -o ../../online/LMMenu.dll menu.c -luser32
