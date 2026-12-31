#!/usr/bin/env bash
# Build the two local services from the supplied KITO and RakNet sources.
set -euo pipefail
cd "$(dirname "$(realpath "$0")")"
CXX=${CXX:-x86_64-w64-mingw32-g++-posix}
bash browser/build.sh
rak=deps/RakNet-3.25/Source
flags=(-std=gnu++11 -O1 -fpermissive -w -pthread -I "$rak" -I config -I src/client/include)
build=$(mktemp -d)
trap 'rm -f -- "$build"/*.o "$build"/LoginServer.exe "$build"/GameServer.exe; rmdir "$build"' EXIT
printf '%s\0' "$rak"/*.cpp | xargs -0 -P8 -n1 bash -c '
    target=$1
    shift
    file=${!#}
    "$@" -o "$target/$(basename "$file").o"
' _ "$build" "$CXX" "${flags[@]}" -c
for service in LoginServer GameServer; do
    "$CXX" "${flags[@]}" src/server/"$service"/"$service".cpp "$build"/*.o -static -lws2_32 -lwinmm -liphlpapi -o "$build/$service.exe"
done
mv "$build/LoginServer.exe" "$build/GameServer.exe" ../server/
