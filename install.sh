#!/bin/sh
# Install radio-shams on Raspberry Pi OS (Bookworm or newer). Run from the repo folder:
#   sh install.sh
set -e
DIR=$(cd "$(dirname "$0")" && pwd)
USER_NAME=$(id -un)
DATA="$HOME/radio-shams-data"

sudo apt-get update
sudo apt-get install -y rtl-sdr python3-numpy python3-matplotlib python3-ephem
# the rtl-sdr package blacklists the DVB-T kernel driver; a reboot applies it

[ -f "$DIR/config.toml" ] || cp "$DIR/config.example.toml" "$DIR/config.toml"
mkdir -p "$DATA"

for unit in radio-shams radio-shams-web; do
  sed -e "s|@USER@|$USER_NAME|" -e "s|@DIR@|$DIR|" -e "s|@DATA@|$DATA|" \
    "$DIR/systemd/$unit.service" | sudo tee /etc/systemd/system/$unit.service >/dev/null
done
sudo systemctl daemon-reload
sudo systemctl enable radio-shams radio-shams-web
echo "Installed. Edit $DIR/config.toml, then reboot (or: sudo systemctl start radio-shams radio-shams-web)."
