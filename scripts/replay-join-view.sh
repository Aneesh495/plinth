#!/usr/bin/env sh
# Run the isolated pure Frege demonstration, not the server.
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
jar="$root/lib/frege3.24.405.jar"
build=$(mktemp -d "${TMPDIR:-/tmp}/plinth-join.XXXXXXXX")
trap 'rm -rf "$build"' EXIT HUP INT TERM
java -cp "$jar" frege.compiler.Main -make -d "$build" \
    -sp "$root/src/main/frege" -fp "$build" \
    "$root/src/main/frege/org/plinth/diff/JoinReplayCLI.fr" >&2
java -cp "$jar:$build" org.plinth.diff.JoinReplayCLI "$@"
