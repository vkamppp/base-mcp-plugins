"""Base MCP Bridge Plugin — utilities for building Base MCP custom plugins.

This plugin provides helper tools for interacting with the Base Agent ecosystem:
- Encoding calldata for send_calls
- Reading on-chain state via eth_call
- Interacting with common Base DeFi protocols (Aerodrome, Morpho, Moonwell, Uniswap V3)
- B20 token operations

Custom plugins produce unsigned calldata that is executed through Base MCP's send_calls tool.
See: https://docs.base.org/agents/plugins/custom-plugins
"""

from __future__ import annotations

import json
import os
from typing import Any

import httpx
from mcp.server import Server

from shared.base_plugin import BasePlugin
from shared.utils import safe_json, truncate

# Base Mainnet chain ID
BASE_CHAIN_ID = 8453
BASE_SEPOLIA_CHAIN_ID = 84532

# Well-known Base contract addresses
KNOWN_CONTRACTS = {
    # Tokens
    "WETH": "0x4200000000000000000000000000000000000006",
    "USDC": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
    "USDbC": "0xd9aAEc86B65D86f6A7B5B1b0c42FFA531710b6CA",
    "DAI": "0x50c5725949A6F0c72E6C4a641F24049A917DB0Cb",
    "cbETH": "0x2Ae3F1Ec7F1F5012CFEab0185bfc7aa3cf0DEc22",
    # DEXs
    "AERODROME_ROUTER": "0xcF77a3Ba9A5CA399B7c97c74d54e5b1Beb874E43",
    "AERODROME_VOTER": "0x16613524e02ad97eDfeF371bC883F2F5d6C480A5",
    "UNISWAP_V3_ROUTER": "0x2626664c2603336E57B271c5C0b26F421741e481",
    "UNISWAP_V3_QUOTER": "0x3d4e44Eb1374240CE5F1B871ab261CD16335B76a",
    # Lending
    "MOONWELL_COMPTROLLER": "0xfBb21d0380bEE3312B33c4353c8936a0F13EF26C",
    "MORPHO_BLUE": "0xBBBBBbbBBb9cC5e90e3b3Af64bdAF62C37EEFFCb",
    # B20 Factory
    "B20_FACTORY": "0x0000000000000000000000000000000000000B20",
}


class BaseMcpBridgePlugin(BasePlugin):
    name = "base_mcp_bridge"
    version = "0.1.0"
    description = (
        "Bridge utilities for building Base MCP custom plugins — "
        "encode calldata, read on-chain state, and interact with Base DeFi"
    )

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.rpc_url = os.environ.get("BASE_RPC_URL", "https://mainnet.base.org")
        self.timeout = int(os.environ.get("RPC_TIMEOUT", "30"))

    async def _rpc_call(self, method: str, params: list[Any]) -> Any:
        """Make a JSON-RPC call to the Base node."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                self.rpc_url,
                json={"jsonrpc": "2.0", "method": method, "params": params, "id": 1},
            )
            data = response.json()
            if "error" in data:
                raise Exception(f"RPC error: {data['error']}")
            return data.get("result")

    def register_tools(self, server: Server) -> None:
        plugin = self

        @server.tool()
        async def get_known_contracts() -> str:
            """Get well-known Base contract addresses for tokens, DEXs, and lending protocols.

            Returns a JSON mapping of contract names to addresses on Base mainnet.
            """
            return safe_json(KNOWN_CONTRACTS)

        @server.tool()
        async def eth_call(to: str, data: str, block: str = "latest") -> str:
            """Execute an eth_call against a Base contract (read-only).

            Args:
                to: Contract address
                data: ABI-encoded calldata (hex string with 0x prefix)
                block: Block number or 'latest'/'pending'
            """
            try:
                result = await plugin._rpc_call(
                    "eth_call", [{"to": to, "data": data}, block]
                )
                return f"Result: {result}"
            except Exception as e:
                return f"Error: {e}"

        @server.tool()
        async def get_token_balance(token_address: str, wallet_address: str) -> str:
            """Get ERC-20 / B20 token balance for a wallet on Base.

            Args:
                token_address: Token contract address
                wallet_address: Wallet address to check
            """
            # balanceOf(address) selector: 0x70a08231
            padded_addr = wallet_address.lower().replace("0x", "").zfill(64)
            calldata = f"0x70a08231{padded_addr}"

            try:
                result = await plugin._rpc_call(
                    "eth_call", [{"to": token_address, "data": calldata}, "latest"]
                )
                balance_wei = int(result, 16) if result else 0
                return safe_json({
                    "token": token_address,
                    "wallet": wallet_address,
                    "balance_raw": str(balance_wei),
                    "balance_hex": result,
                })
            except Exception as e:
                return f"Error getting balance: {e}"

        @server.tool()
        async def encode_erc20_approve(
            spender: str, amount_raw: str = "115792089237316195423570985008687907853269984665640564039457584007913129639935"
        ) -> str:
            """Encode ERC-20 approve calldata for use with send_calls.

            Args:
                spender: Address to approve
                amount_raw: Raw token amount (default: max uint256 for unlimited approval)
            """
            # approve(address,uint256) selector: 0x095ea7b3
            padded_spender = spender.lower().replace("0x", "").zfill(64)
            padded_amount = hex(int(amount_raw))[2:].zfill(64)
            calldata = f"0x095ea7b3{padded_spender}{padded_amount}"

            return safe_json({
                "calldata": calldata,
                "description": f"Approve {spender} to spend tokens",
                "send_calls_format": {
                    "to": "<TOKEN_ADDRESS>",
                    "data": calldata,
                    "value": "0x0",
                },
            })

        @server.tool()
        async def encode_erc20_transfer(to: str, amount_raw: str) -> str:
            """Encode ERC-20 transfer calldata for use with send_calls.

            Args:
                to: Recipient address
                amount_raw: Raw token amount (with decimals already applied)
            """
            # transfer(address,uint256) selector: 0xa9059cbb
            padded_to = to.lower().replace("0x", "").zfill(64)
            padded_amount = hex(int(amount_raw))[2:].zfill(64)
            calldata = f"0xa9059cbb{padded_to}{padded_amount}"

            return safe_json({
                "calldata": calldata,
                "description": f"Transfer {amount_raw} tokens to {to}",
                "send_calls_format": {
                    "to": "<TOKEN_ADDRESS>",
                    "data": calldata,
                    "value": "0x0",
                },
            })

        @server.tool()
        async def get_eth_balance(wallet_address: str) -> str:
            """Get native ETH balance for a wallet on Base.

            Args:
                wallet_address: Wallet address to check
            """
            try:
                result = await plugin._rpc_call("eth_getBalance", [wallet_address, "latest"])
                balance_wei = int(result, 16) if result else 0
                balance_eth = balance_wei / 1e18
                return safe_json({
                    "wallet": wallet_address,
                    "balance_wei": str(balance_wei),
                    "balance_eth": f"{balance_eth:.6f}",
                })
            except Exception as e:
                return f"Error: {e}"

        @server.tool()
        async def get_block_number() -> str:
            """Get the latest block number on Base."""
            try:
                result = await plugin._rpc_call("eth_blockNumber", [])
                block = int(result, 16)
                return f"Latest block: {block} (0x{block:x})"
            except Exception as e:
                return f"Error: {e}"

        @server.tool()
        async def build_send_calls_payload(calls_json: str, chain: str = "base") -> str:
            """Build a complete send_calls payload for Base MCP execution.

            Takes a JSON array of {to, data, value} objects and formats them
            for Base MCP's send_calls tool.

            Args:
                calls_json: JSON array of call objects with 'to', 'data', 'value' fields
                chain: Target chain (default: 'base')
            """
            try:
                calls = json.loads(calls_json)
                if not isinstance(calls, list):
                    return "Error: Expected a JSON array of call objects"

                formatted_calls = []
                for i, call in enumerate(calls):
                    if "to" not in call:
                        return f"Error: Call {i} missing 'to' field"
                    formatted_calls.append({
                        "to": call["to"],
                        "data": call.get("data", "0x"),
                        "value": call.get("value", "0x0"),
                    })

                payload = {
                    "calls": formatted_calls,
                    "chain": chain,
                    "description": f"Batch of {len(formatted_calls)} contract calls on {chain}",
                }
                return safe_json(payload)
            except json.JSONDecodeError:
                return "Error: Invalid JSON array"
