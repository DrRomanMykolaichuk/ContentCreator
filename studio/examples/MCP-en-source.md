# From a Python function to an MCP tool

An instructor wants to count records in a small training data set. An agent needs a tool description, input data and an execution result.

Python function — computes a result from the supplied arguments.
@mcp.tool() decorator — registers a function as a tool on a FastMCP server.
MCP server — exposes the tool and handles tool calls.
MCP client — requests the tool list and sends tool calls to the server.

1. Write count_rows(values) to return len(values).
2. Test the function locally with three records and an empty list.
3. Create a FastMCP instance and add @mcp.tool() above the function definition.
4. Start the server and connect a client.
5. Request tools/list and verify the name and input schema of count_rows.
6. Invoke count_rows through tools/call with three records and compare the result to the local test.

Case | The function counts rows correctly but is absent from the running server’s tool list. Which code change should you check first? | The @mcp.tool() registration above the function | The number of records in the test input | The wording of the agent’s final answer | The local computation already works. FastMCP needs the function to be registered before it appears in the tool list.

Source | https://modelcontextprotocol.io/docs/develop/build-server
Source | https://modelcontextprotocol.io/specification/2025-06-18/server/tools
