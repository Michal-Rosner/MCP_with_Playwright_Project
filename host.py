import asyncio
import os
from contextlib import AsyncExitStack

from dotenv import load_dotenv
from google import genai
from google.genai import types
from client import MCPClient

load_dotenv()


class ChatHost:
    def __init__(self):
        self.mcp_clients: list[MCPClient] = [
            MCPClient("./weather_USA.py"),
            MCPClient("./weather_Israel.py"),
        ]
        self.tool_clients: dict[str, tuple[MCPClient, str]] = {}
        self.clients_connected = False
        self.exit_stack = AsyncExitStack()

        # For Netfree (אם יש שגיאת SSL אפשר להשאיר את verify=False)
        self.gemini = genai.Client(
            api_key=os.getenv("GEMINI_API_KEY"),
            http_options=types.HttpOptions(client_args={"verify": False}),
        )

    async def connect_mcp_clients(self):
        """Connect all configured MCP clients once."""
        if self.clients_connected:
            return

        for client in self.mcp_clients:
            if client.session is None:
                await client.connect_to_server()

        if not self.mcp_clients:
            raise RuntimeError("No MCP clients are connected")

        self.clients_connected = True

    async def get_available_tools(self) -> list[types.Tool]:
        """Collect tools from all MCP clients and map them back to their owner."""
        await self.connect_mcp_clients()
        self.tool_clients = {}
        function_declarations: list[types.FunctionDeclaration] = []

        for client in self.mcp_clients:
            if client.session is None:
                print(f"Warning: MCP client {client.client_name} is not connected, skipping")
                continue

            try:
                response = await client.session.list_tools()
                for tool in response.tools:
                    exposed_name = f"{client.client_name}__{tool.name}"
                    if exposed_name in self.tool_clients:
                        raise RuntimeError(f"Duplicate tool name detected: {exposed_name}")

                    self.tool_clients[exposed_name] = (client, tool.name)
                    function_declarations.append(
                        types.FunctionDeclaration(
                            name=exposed_name,
                            description=f"[{client.client_name}] {tool.description}",
                            parameters_json_schema=tool.inputSchema,
                        )
                    )
            except Exception as e:
                print(f"Warning: Failed to get tools from {client.client_name}: {str(e)}")
                continue

        if not function_declarations:
            raise RuntimeError("No tools available from any MCP client")

        return [types.Tool(function_declarations=function_declarations)]

    async def _generate_with_retry(self, contents: list[types.Content], tools: list[types.Tool], retries: int = 3):
        """Call Gemini with a short retry on temporary 503 errors."""
        for attempt in range(retries):
            try:
                return self.gemini.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=contents,
                    config=types.GenerateContentConfig(tools=tools),
                )
            except Exception as e:
                if "503" in str(e) and attempt < retries - 1:
                    await asyncio.sleep(2 * (attempt + 1))
                    continue
                raise

    async def process_query(self, query: str) -> str:
        """Process a query using Gemini and available MCP tools."""
        contents = [
            types.Content(role="user", parts=[types.Part.from_text(text=query)])
        ]
        available_tools = await self.get_available_tools()
        final_text = []

        while True:
            response = await self._generate_with_retry(contents, available_tools)
            candidate_content = response.candidates[0].content
            contents.append(candidate_content)

            tool_response_parts = []
            saw_tool_use = False

            for part in candidate_content.parts or []:
                if part.text:
                    final_text.append(part.text)

                if not part.function_call:
                    continue

                saw_tool_use = True
                tool_name = part.function_call.name
                tool_args = dict(part.function_call.args or {})

                if tool_name not in self.tool_clients:
                    raise RuntimeError(f"Unknown tool requested by model: {tool_name}")

                client, original_tool_name = self.tool_clients[tool_name]
                if client.session is None:
                    raise RuntimeError(f"MCP client {client.client_name} is not connected")

                result = await client.session.call_tool(original_tool_name, tool_args)
                final_text.append(f"[Calling tool {tool_name} with args {tool_args}]")

                tool_output = "\n".join(
                    item.text for item in result.content if hasattr(item, "text")
                )
                tool_response_parts.append(
                    types.Part.from_function_response(
                        name=tool_name,
                        response={"result": tool_output},
                    )
                )

            if not saw_tool_use:
                break

            contents.append(types.Content(role="user", parts=tool_response_parts))

        return "\n".join(final_text)

    async def chat_loop(self):
        """Run an interactive chat loop."""
        print("\nMCP Client Started!")
        print("Type your queries or 'quit' to exit.")

        while True:
            try:
                query = input("\nQuery: ").strip()

                if query.lower() == "quit":
                    break

                response = await self.process_query(query)
                print("\n" + response)

            except Exception as e:
                print(f"\nchat_loop Error: {str(e)}")

    async def cleanup(self):
        """Clean up resources."""
        for client in reversed(self.mcp_clients):
            await client.cleanup()
        await self.exit_stack.aclose()


async def main():
    host = ChatHost()
    try:
        await host.chat_loop()
    finally:
        await host.cleanup()


if __name__ == "__main__":
    asyncio.run(main())