set -e
export ZIG_GLOBAL_CACHE_DIR="$PWD/zig-cache"
export ZIG_LOCAL_CACHE_DIR="$PWD/zig-local"
zig cc -target x86_64-linux-musl -static -Os -s start.c -o StudentPlanner
zig rc /fo planner.res planner.rc
zig cc -target x86_64-windows-gnu -Os -s -Wl,--subsystem,windows start.c planner.res -luser32 -o StudentPlanner.exe
file StudentPlanner StudentPlanner.exe
