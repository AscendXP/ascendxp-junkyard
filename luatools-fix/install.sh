#!/usr/bin/env bash

set -e

# Prevent running as root
if [ "$EUID" -eq 0 ]; then
    echo "Error: Do not run this script as root or with sudo."
    exit 1
fi

REPO="https://raw.githubusercontent.com/AscendXP/ascendxp-junkyard/main/luatools-fix"

TMP_DIR=$(mktemp -d)
trap 'rm -rf "$TMP_DIR"' EXIT

echo "Downloading files..."

curl -fL "$REPO/luatools.js" -o "$TMP_DIR/luatools.js"
curl -fL "$REPO/cloud_redirect_cli" -o "$TMP_DIR/cloud_redirect_cli"
curl -fL "$REPO/cloud_redirect.so" -o "$TMP_DIR/cloud_redirect.so"

# Install LuaTools icon fix
echo "Installing LuaTools icon fix..."

mkdir -p "$HOME/.local/share/Lumen/luatools/public"

install -m 644 "$TMP_DIR/luatools.js" \
    "$HOME/.local/share/Lumen/luatools/public/luatools.js"

# Install 64-bit CloudRedirect
echo "Installing 64-bit CloudRedirect..."

mkdir -p "$HOME/.local/share/CloudRedirect"

install -m 755 "$TMP_DIR/cloud_redirect_cli" \
    "$HOME/.local/share/CloudRedirect/cloud_redirect_cli"

install -m 755 "$TMP_DIR/cloud_redirect.so" \
    "$HOME/.local/share/CloudRedirect/cloud_redirect.so"

# Update SLSsteam configuration
echo "Updating SLSsteam configuration..."

CONFIG="$HOME/.config/SLSsteam/config.yaml"

if [ -f "$CONFIG" ]; then
    if grep -q '^DisableCloud:' "$CONFIG"; then
        sed -i 's/^DisableCloud:.*/DisableCloud: no/' "$CONFIG"
    else
        printf '\nDisableCloud: no\n' >> "$CONFIG"
    fi

    echo "SLSsteam configuration updated."
else
    echo "Warning: SLSsteam config.yaml not found. Skipping."
fi

echo ""
echo "Installation completed successfully!"
killall steam 2>/dev/null || true
killall lumen 2>/dev/null || true
