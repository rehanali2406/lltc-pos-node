#!/usr/bin/env bash
set -euo pipefail

NODE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUN_USER="${SUDO_USER:-$USER}"
BIN_DIR="$NODE_DIR/bin"
PRYSM_VER="v7.5.0"

echo "=== LinkLooot (Chain ID 7011) PoS Node Setup ==="
echo "Directory: $NODE_DIR | User: $RUN_USER"

mkdir -p "$BIN_DIR" "$NODE_DIR/el-data" "$NODE_DIR/cl-data"

# Generate JWT secret if missing
if [ ! -f "$NODE_DIR/jwt.hex" ]; then
  openssl rand -hex 32 | tr -d '\n' > "$NODE_DIR/jwt.hex"
  chmod 600 "$NODE_DIR/jwt.hex"
  echo "[+] Generated jwt.hex"
fi

# Download Prysm v7.5.0 if missing
if [ ! -x "$BIN_DIR/beacon-chain" ]; then
  echo "[+] Downloading Prysm $PRYSM_VER..."
  curl -fsSL "https://github.com/OffchainLabs/prysm/releases/download/${PRYSM_VER}/beacon-chain-${PRYSM_VER}-linux-amd64" -o "$BIN_DIR/beacon-chain"
  curl -fsSL "https://github.com/OffchainLabs/prysm/releases/download/${PRYSM_VER}/validator-${PRYSM_VER}-linux-amd64" -o "$BIN_DIR/validator"
  chmod +x "$BIN_DIR/beacon-chain" "$BIN_DIR/validator"
fi

# Check Geth binary
if [ ! -x "$BIN_DIR/geth" ]; then
  echo "[!] Place Geth (v1.17.10+) binary at $BIN_DIR/geth and re-run."
  exit 1
fi

# Check genesis.ssz
if [ ! -f "$NODE_DIR/cl/genesis.ssz" ]; then
  echo "[!] Missing $NODE_DIR/cl/genesis.ssz (add official launch genesis.ssz)."
  exit 1
fi

# Init EL genesis if not yet initialized
if [ ! -d "$NODE_DIR/el-data/geth" ]; then
  "$BIN_DIR/geth" init --datadir "$NODE_DIR/el-data" "$NODE_DIR/el/genesis.json"
  echo "[+] Initialized EL genesis"
fi

# Install systemd services
for svc in lltc-geth lltc-beacon; do
  sed -e "s|__USER__|$RUN_USER|g" -e "s|__NODE_DIR__|$NODE_DIR|g" \
    "$NODE_DIR/systemd/${svc}.service.tmpl" | sudo tee "/etc/systemd/system/${svc}.service" >/dev/null
done

sudo chown -R "$RUN_USER:$RUN_USER" "$NODE_DIR"
sudo systemctl daemon-reload
sudo systemctl enable lltc-geth lltc-beacon
echo "[+] Done. Start with: sudo systemctl start lltc-geth lltc-beacon"
