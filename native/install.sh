#!/bin/bash
# Installs Kludge Knight for this user, and one udev rule so that the keyboard can be changed without root.
# Run it again to update. "install.sh --remove" takes everything away again except the settings.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
app=~/.local/share/kludgeknight
bin=~/.local/bin/kludgeknight
menu=~/.local/share/applications/kludgeknight.desktop
rule=/etc/udev/rules.d/70-kludgeknight.rules

if [ "${1:-}" = --remove ]; then
    rm -rf "$app" "$bin" "$menu"
    if [ -e "$rule" ]; then sudo rm "$rule"; fi
    echo "Removed. Settings are still in ~/.config/kludgeknight."
    exit
fi

for need in ffmpeg python3; do
    command -v "$need" >/dev/null || echo "Note: $need is missing"
done
python3 -c "import PyQt6.QtQuick" 2>/dev/null || echo "Note: the window needs PyQt6 with QtQuick (Arch: python-pyqt6 qt6-declarative)"

mkdir -p "$app" "$(dirname "$bin")" "$(dirname "$menu")"
rm -rf "$app/kludgeknight" "$app/rk"
cp -r "$here/kludgeknight" "$app/"
mkdir "$app/rk"
(cd "$here/../public/rk" && find . \( -name "*.ini" -o -path "*/en/led.xml" \) -print0 | tar c --null -T -) | tar x -C "$app/rk"

cat > "$bin" <<EOF
#!/bin/sh
export PYTHONPATH="$app"
exec python3 -m kludgeknight "\$@"
EOF
chmod +x "$bin"
cat > "$menu" <<EOF
[Desktop Entry]
Type=Application
Name=Kludge Knight
Comment=Keys, lighting and videos on Royal Kludge keyboards
Exec=$bin
Icon=input-keyboard
Categories=Settings;HardwareSettings;Utility;
EOF

if ! cmp -s "$here/70-kludgeknight.rules" "$rule"; then
    echo "The udev rule needs your password:"
    sudo install -m644 "$here/70-kludgeknight.rules" "$rule"
    sudo udevadm control --reload
    sudo udevadm trigger --action=add --subsystem-match=hidraw
fi
echo "Installed. Open Kludge Knight from the menu, or run: kludgeknight list"
