# 🔗 Base MCP Bridge Plugin

Bridge utilities for building [Base MCP custom plugins](https://docs.base.org/agents/plugins/custom-plugins). Provides tools for encoding calldata, reading on-chain state, and interacting with Base DeFi protocols.

## How Base MCP Custom Plugins Work

Base MCP custom plugins produce *unsigned calldata* that gets executed through Base MCP's `send_calls` tool. This bridge plugin helps you:

1. **Read on-chain state** — query balances, contract storage, block numbers
2. **Encode calldata** — build ERC-20 approve/transfer calls
3. **Build send_calls payloads** — format batched contract calls for Base MCP

## Tools

| Tool | Description |
|------|-------------|
| `get_known_contracts` | Get well-known Base contract addresses |
| `eth_call` | Execute read-only calls against Base contracts |
| `get_token_balance` | Get ERC-20/B20 token balance |
| `get_eth_balance` | Get native ETH balance |
| `encode_erc20_approve` | Encode ERC-20 approve calldata |
| `encode_erc20_transfer` | Encode ERC-20 transfer calldata |
| `get_block_number` | Get latest Base block number |
| `build_send_calls_payload` | Format calls for Base MCP's send_calls |

## Well-Known Contracts

- **Tokens**: WETH, USDC, USDbC, DAI, cbETH
- **DEXs**: Aerodrome Router, Uniswap V3 Router/Quoter
- **Lending**: Moonwell Comptroller, Morpho Blue
- **B20**: B20 Factory Precompile

## Configuration

| Env Variable | Default | Description |
|-------------|---------|-------------|
| `BASE_RPC_URL` | `https://mainnet.base.org` | Base JSON-RPC endpoint |
| `RPC_TIMEOUT` | `30` | RPC request timeout in seconds |
