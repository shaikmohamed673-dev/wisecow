#!/usr/bin/env bash
# Adapted from https://github.com/nyrahul/wisecow; see the upstream Apache-2.0 license.
# Changes: container configuration, input validation, response headers, and cleanup.
set -eu

SRVPORT="${PORT:-4499}"
RSPFILE="${RSPFILE:-/tmp/wisecow-response}"

if ! [[ "$SRVPORT" =~ ^[0-9]+$ ]] || [ "$SRVPORT" -lt 1 ] || [ "$SRVPORT" -gt 65535 ]; then
    echo "PORT must be an integer between 1 and 65535." >&2
    exit 2
fi

prerequisites() {
    local missing=0
    for command_name in cowsay fortune nc; do
        if ! command -v "$command_name" >/dev/null 2>&1; then
            echo "Required command not found: $command_name" >&2
            missing=1
        fi
    done
    if [ "$missing" -ne 0 ]; then
        exit 1
    fi
}

handle_request() {
    local request_line wisdom
    IFS= read -r request_line || true
    wisdom="$(fortune)"
    printf 'HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nConnection: close\r\n\r\n<pre>%s</pre>\n' \
        "$(cowsay "$wisdom")" > "$RSPFILE"
}

cleanup() {
    rm -f -- "$RSPFILE"
}

main() {
    prerequisites
    rm -f -- "$RSPFILE"
    mkfifo -- "$RSPFILE"
    trap cleanup EXIT
    trap 'exit 0' INT TERM
    echo "Wisecow serving on port $SRVPORT"

    while true; do
        cat "$RSPFILE" | nc -lN "$SRVPORT" | handle_request
        sleep 0.01
    done
}

main "$@"
