# Configuration

Set these values through environment variables or a `.env` file. Environment
variables take precedence. Omitted settings use the defaults below.

| Variable | Default | Purpose |
| --- | --- | --- |
| `VARIATION_NORMALIZER_API_URL` | `http://localhost:8001/variation` | Base URL of your Variation Normalizer service. |
| `VARIATION_NORMALIZER_API_TIMEOUT` | `10` seconds | Timeout for the HTTP connection and each response read. |
| `VARIATION_NORMALIZER_MAX_RESPONSE_BYTES` | `1048576` bytes (1 MiB) | Maximum response size accepted from Variation Normalizer. Larger responses return an error. |
| `VARIATION_NORMALIZER_MAX_CALLS_PER_MINUTE` | `30` | Maximum upstream requests in a rolling minute. |
| `VARIATION_NORMALIZER_MAX_CALLS_PER_HOUR` | `500` | Maximum upstream requests in a rolling hour. |

Each MCP server process counts requests from both tools toward both limits.
When either limit is reached, the server rejects calls until both windows have capacity.
