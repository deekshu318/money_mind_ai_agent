import os
import json
import asyncio
from typing import Dict, List, Any, Optional
import httpx
from mcp import ClientSession
from mcp.client.sse import sse_client

MOCK_USER = "9999999999"
FI_MCP_URL = "https://mcp.fi.money:8080/mcp/stream"

class FiMcpClient:
    """
    Client wrapper for Fi Money MCP Server.
    Supports local mock files for demo mode and live SSE transport for real accounts.
    """
    def __init__(self, phone_number: str, passcode: Optional[str] = None):
        self.phone_number = phone_number.strip()
        self.passcode = passcode.strip() if passcode else None
        self.is_demo = (self.phone_number == MOCK_USER)
        
        # Paths for mock data
        self.mock_dir = os.path.join(
            os.path.dirname(__file__), "mock_data", MOCK_USER
        )

    def _load_mock_file(self, filename: str) -> Any:
        filepath = os.path.join(self.mock_dir, filename)
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Mock file not found: {filepath}")
        with open(filepath, "r") as f:
            return json.load(f)

    async def fetch_net_worth(self) -> Dict[str, Any]:
        if self.is_demo:
            # Simulate a brief delay
            await asyncio.sleep(0.5)
            return self._load_mock_file("fetch_net_worth.json")
        
        # Real SSE Connection Flow
        return await self._call_real_mcp_tool("fetch_net_worth")

    async def fetch_transactions(self) -> List[Dict[str, Any]]:
        if self.is_demo:
            await asyncio.sleep(0.5)
            return self._load_mock_file("fetch_transactions.json")
            
        return await self._call_real_mcp_tool("fetch_transactions")

    async def fetch_mutual_funds(self) -> List[Dict[str, Any]]:
        if self.is_demo:
            await asyncio.sleep(0.5)
            return self._load_mock_file("fetch_mutual_funds.json")
            
        return await self._call_real_mcp_tool("fetch_mutual_funds")

    async def fetch_stocks(self) -> List[Dict[str, Any]]:
        if self.is_demo:
            await asyncio.sleep(0.5)
            return self._load_mock_file("fetch_stocks.json")
            
        return await self._call_real_mcp_tool("fetch_stocks")

    async def fetch_loans(self) -> List[Dict[str, Any]]:
        if self.is_demo:
            await asyncio.sleep(0.5)
            return self._load_mock_file("fetch_loans.json")
            
        return await self._call_real_mcp_tool("fetch_loans")

    async def fetch_credit_cards(self) -> List[Dict[str, Any]]:
        if self.is_demo:
            await asyncio.sleep(0.5)
            return self._load_mock_file("fetch_credit_cards.json")
            
        return await self._call_real_mcp_tool("fetch_credit_cards")

    async def _call_real_mcp_tool(self, tool_name: str, arguments: Optional[Dict[str, Any]] = None) -> Any:
        """
        Connects to the live Fi Money MCP server via SSE, logs in using phone + passcode,
        and invokes the requested tool.
        """
        # If we need passcode/phone, pass them to headers or request
        # Note: the standard Fi app passcode flow generates a link or uses headers
        headers = {
            "X-Phone-Number": self.phone_number,
        }
        if self.passcode:
            headers["X-Passcode"] = self.passcode

        try:
            # We connect to the stream
            async with sse_client(FI_MCP_URL, headers=headers) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    
                    # Call the tool on the server
                    result = await session.call_tool(tool_name, arguments or {})
                    
                    # Assuming the result is standard MCP content block
                    if hasattr(result, "content") and result.content:
                        # Extract the text and parse it
                        text_data = result.content[0].text
                        return json.loads(text_data)
                    return result
        except Exception as e:
            raise ConnectionError(
                f"Failed to connect to Fi Money MCP Server: {str(e)}. "
                "Ensure you have authorized the connection in your Fi App "
                "(Net Worth > Talk to AI) and generated a valid passcode."
            )
