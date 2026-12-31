# LinkLooot (LLTC) — PoS Node Setup (Chain ID: 7011)

Official Proof-of-Stake node configuration and deployment scripts for LinkLooot Mainnet (Chain ID: 7011) using Geth (v1.17.10+) and Prysm (v7.5.0).

Legacy PoW source tree: https://github.com/rehanali2406/kilorig-core-geth

## Quick Start
1. git clone https://github.com/rehanali2406/elink-pos-node.git
2. cd elink-pos-node
3. Place Geth (v1.17.10+) at ./bin/geth and official genesis.ssz at ./cl/genesis.ssz
4. bash scripts/install.sh
5. sudo systemctl start lltc-geth lltc-beacon
