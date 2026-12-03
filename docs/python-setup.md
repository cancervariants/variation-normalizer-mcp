# Python setup

Use Python 3.13 or later to install the MCP server and connect Claude Desktop
or Codex CLI. Keep the [Variation Normalizer HTTP API](variation-normalizer-service-setup.md)
running while you use the tools.

## Prerequisites

Install the AI client you want to use:
[Claude Desktop](https://support.claude.com/en/articles/10065433-install-claude-desktop)
or [Codex CLI](https://learn.chatgpt.com/docs/codex/cli#getting-started).

## Install the MCP server

In a terminal, install from [PyPI](https://pypi.org/project/variation_normalizer_mcp):

```shell
python3 -m pip install variation_normalizer_mcp
```

## Find the server command

Find the executable:

```shell
command -v variation-normalizer-mcp
```

If nothing prints, activate the virtual environment where you installed the
server and try again. Save the printed path. Use it as the command if your
agent cannot find `variation-normalizer-mcp`. For a virtual environment, it
might look like:

```text
/absolute/path/to/.venv/bin/variation-normalizer-mcp
```

## Connect your AI agent

Set `VARIATION_NORMALIZER_API_URL` to your service's URL. See the
[configuration reference](configuration.md) for other settings.

### Claude Desktop

1. Open **Settings → Developer → Edit Config** to find
`claude_desktop_config.json`
2. Add this entry to `mcpServers`, keeping any existing server entries:

  ```json
  {
    "mcpServers": {
      "variation-normalizer-mcp": {
        "command": "/absolute/path/to/.venv/bin/variation-normalizer-mcp",
        "env": {
          "VARIATION_NORMALIZER_API_URL": "http://localhost:8001/variation"
        }
      }
    }
  }
  ```

  If Claude Desktop cannot find the command, replace the `command` value with
  the full executable path.

1. Save the file, fully quit Claude Desktop, and reopen it.

See the [Claude Desktop MCP guide](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop)
for more setup options and troubleshooting.

### Codex CLI

In a terminal, add the MCP server with `VARIATION_NORMALIZER_API_URL` set to
`http://localhost:8001/variation`:

```shell
codex mcp add variation-normalizer-mcp --env VARIATION_NORMALIZER_API_URL=http://localhost:8001/variation -- variation-normalizer-mcp
```

Confirm that the saved server list includes `variation-normalizer-mcp`:

```shell
codex mcp list
```

See the [Codex MCP documentation](https://developers.openai.com/codex/mcp/)
and [CLI reference](https://developers.openai.com/codex/cli/reference/)
for more configuration options and commands.

#### Change saved settings

##### Config file

Edit the server's environment variable in `~/.codex/config.toml`:

```toml
[mcp_servers.variation-normalizer-mcp.env]
VARIATION_NORMALIZER_API_URL = "http://localhost:8001/variation"
```

##### CLI

In a terminal, inspect the current entry, remove it, and add it again with
all settings you want to keep. For example, to change the API URL:

```shell
codex mcp get variation-normalizer-mcp
codex mcp remove variation-normalizer-mcp
codex mcp add variation-normalizer-mcp --env VARIATION_NORMALIZER_API_URL=http://localhost:9000/variation -- variation-normalizer-mcp
```

## Check the connection

- **Claude Desktop:** In a new chat, open **Add files, connectors, and more →
  Connectors → Manage connectors** and select `variation-normalizer-mcp`.
- **Codex CLI:** Run `codex` in a terminal to start a new session, then enter
  `/mcp`. You should see `variation-normalizer-mcp: connected (2 tools)`.

If you're having issues, see [Troubleshooting](#troubleshooting).

### Optional: check tools from the terminal

With Node.js and `npx` installed, you can use the
[MCP Inspector](https://modelcontextprotocol.io/docs/tools/inspector) to list
tools independently of your agent:

```shell
npx @modelcontextprotocol/inspector --cli variation-normalizer-mcp --method tools/list
```

The Inspector checks tool discovery; it does not check API connectivity.

## Use the tools

Return to the [Use the tools with your AI agent](quickstart.md#use-the-tools-with-your-ai-agent)
in the Quickstart to try the Variation Normalizer tools.

## Troubleshooting

### Variation Normalizer HTTP API is unavailable

Make sure the [Variation Normalizer HTTP API](variation-normalizer-service-setup.md#start-the-variation-normalizer-http-api)
is running and keep it running while you use the tools. In your agent's MCP
configuration, set `VARIATION_NORMALIZER_API_URL` to that instance's base URL,
including the correct host, port, and path. For example, `http://localhost:8001/variation` works
only if the API is running there and your MCP server can reach it.

After changing `VARIATION_NORMALIZER_API_URL`, restart your agent so it uses
the updated value.

### Agent cannot find `variation-normalizer-mcp`

If `variation-normalizer-mcp` fails to start, its tools may be missing in
Claude Desktop, or Codex CLI may show it as failed with 0 tools. Your agent may
be unable to find the executable because its `PATH` differs from your
terminal's, especially if you installed `variation-normalizer-mcp` in a
virtual environment.

Find the executable in the terminal where you installed it:

```shell
command -v variation-normalizer-mcp
```

If nothing prints, activate the virtual environment where you installed the
server and try again. In the examples below, replace
`/home/git/variation-normalizer-mcp/.venv/bin/variation-normalizer-mcp` with
the full path printed by `command -v variation-normalizer-mcp`. Restart your
agent after saving the change.

#### Claude Desktop

Replace the `command` value for `variation-normalizer-mcp` in `claude_desktop_config.json`:

```json
"command": "/home/git/variation-normalizer-mcp/.venv/bin/variation-normalizer-mcp"
```

#### Codex CLI

In `~/.codex/config.toml`, replace the `command` value under
`[mcp_servers.variation-normalizer-mcp]`:

```toml
[mcp_servers.variation-normalizer-mcp]
command = "/home/git/variation-normalizer-mcp/.venv/bin/variation-normalizer-mcp"
```

Or run this in a terminal to add the server with the full executable path:

```shell
codex mcp add variation-normalizer-mcp --env VARIATION_NORMALIZER_API_URL=http://localhost:8001/variation -- "/home/git/variation-normalizer-mcp/.venv/bin/variation-normalizer-mcp"
```

### Still having trouble?

Please [open an issue](https://github.com/cancervariants/variation-normalizer-mcp/issues/new)
with exact steps to reproduce the problem, the expected result, and the full
error message or status. Include your operating system, agent name and version,
`variation-normalizer-mcp` version, and relevant MCP configuration.
Remove credentials and other sensitive information before posting.
