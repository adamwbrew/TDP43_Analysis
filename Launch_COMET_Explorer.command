#!/bin/bash
# Open the saved offline app. No analysis or raw-data access is needed.
set -euo pipefail
COMET_ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$COMET_ROOT"
COMET_APP_DIR="$COMET_ROOT/outputs/app"
COMET_INDEX="$COMET_APP_DIR/index.html"
COMET_BUNDLE="$COMET_APP_DIR/COMET_Explorer.zip"
COMET_MANIFEST="$COMET_APP_DIR/bundle_manifest.json"
COMET_REFRESH=0
if [[ "${1:-}" == "--refresh-app" ]]; then COMET_REFRESH=1; shift; fi

if [[ -L "$COMET_INDEX" || ( -e "$COMET_INDEX" && ! -f "$COMET_INDEX" ) ]]; then
    echo "The app must be a regular local HTML file. See README.md."
    exit 1
fi
if [[ ! -f "$COMET_INDEX" || "$COMET_REFRESH" == 1 ]]; then
    if [[ ! -f "$COMET_BUNDLE" || ! -f "$COMET_MANIFEST" ]]; then
        echo "The saved app bundle is missing. Download the complete project described in README.md."
        exit 1
    fi
    COMET_EXPECTED_ARCHIVE="$(/usr/bin/plutil -extract archive_sha256 raw -o - "$COMET_MANIFEST")"
    COMET_EXPECTED_HTML="$(/usr/bin/plutil -extract html_sha256 raw -o - "$COMET_MANIFEST")"
    COMET_HTML_BYTES="$(/usr/bin/plutil -extract html_bytes raw -o - "$COMET_MANIFEST")"
    [[ "$COMET_EXPECTED_ARCHIVE" =~ ^[[:xdigit:]]{64}$ && "$COMET_EXPECTED_HTML" =~ ^[[:xdigit:]]{64}$ ]]
    [[ "$COMET_HTML_BYTES" =~ ^[0-9]+$ ]]
    (( COMET_HTML_BYTES > 0 && COMET_HTML_BYTES <= 1073741824 ))
    COMET_ARCHIVE_HASH="$(/usr/bin/shasum -a 256 "$COMET_BUNDLE" | /usr/bin/awk '{print $1}')"
    if [[ "$COMET_ARCHIVE_HASH" != "$COMET_EXPECTED_ARCHIVE" || "$(/usr/bin/unzip -Z -1 "$COMET_BUNDLE")" != "index.html" ]]; then
        echo "The app bundle did not match its manifest. Download a fresh copy."
        exit 1
    fi
    COMET_TEMP="$(/usr/bin/mktemp "$COMET_APP_DIR/.comet-index.XXXXXX")"
    trap 'rm -f "$COMET_TEMP"' EXIT
    (ulimit -f 2097152; /usr/bin/unzip -p "$COMET_BUNDLE" index.html > "$COMET_TEMP")
    COMET_EXTRACTED_HASH="$(/usr/bin/shasum -a 256 "$COMET_TEMP" | /usr/bin/awk '{print $1}')"
    if [[ "$COMET_EXTRACTED_HASH" != "$COMET_EXPECTED_HTML" || "$(/usr/bin/stat -f %z "$COMET_TEMP")" != "$COMET_HTML_BYTES" ]]; then
        echo "The extracted app failed validation. Your existing app is preserved."
        exit 1
    fi
    if [[ -f "$COMET_INDEX" && "$COMET_REFRESH" == 1 ]]; then
        COMET_BACKUP="$COMET_APP_DIR/index.before-refresh.$(/bin/date -u +%Y%m%dT%H%M%SZ).$$.html"
        /bin/cp -p "$COMET_INDEX" "$COMET_BACKUP"
        /bin/mv "$COMET_TEMP" "$COMET_INDEX"
        echo "Previous app saved as $(basename "$COMET_BACKUP")"
    elif [[ ! -e "$COMET_INDEX" ]]; then
        /bin/ln "$COMET_TEMP" "$COMET_INDEX" || [[ -f "$COMET_INDEX" && ! -L "$COMET_INDEX" ]]
    fi
    /bin/rm -f "$COMET_TEMP"
    trap - EXIT
fi

# An explicit server option retains the standard-library local-server workflow.
if [[ "$#" -gt 0 ]]; then
    if [[ -x "$COMET_ROOT/.venv/bin/python" ]]; then
        COMET_PYTHON="$COMET_ROOT/.venv/bin/python"
    elif command -v python3 >/dev/null 2>&1; then
        COMET_PYTHON="$(command -v python3)"
    else
        echo "Python is unavailable; opening the saved app directly."
        exec open "$COMET_INDEX"
    fi
    exec "$COMET_PYTHON" "$COMET_ROOT/scripts/serve_app.py" "$@"
fi
exec open "$COMET_INDEX"
