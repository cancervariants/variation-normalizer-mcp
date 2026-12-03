# Quickstart

Your AI agent starts the MCP server and connects to it over stdio.

## Prepare Variation Normalizer

The MCP server needs a running Variation Normalizer HTTP API. If you already
have one, note its base URL. Otherwise, follow the
[Variation Normalizer service setup guide](variation-normalizer-service-setup.md).
Keep the API running while you use the tools.

## Set up the MCP server

Follow [Python setup](python-setup.md) to install the server, configure your
agent, and verify the connection. Set `VARIATION_NORMALIZER_API_URL` to your
service's base URL. The [configuration reference](configuration.md) lists
optional settings and defaults.

## Use the tools with your AI agent

Send the prompts below to your connected AI agent to explore the tools and
ask for all available VRS representations or a single preferred representation.
Follow the examples in the same conversation so the agent can refer to earlier results.
Each example describes what to expect; the agent's wording may vary.

### See what tools are available

> What tools are available through the Variation Normalizer MCP server?

The response should list `to_vrs` and `normalize` with a brief description of each.

### Check supported nomenclatures

> What kinds of variant descriptions can I give you? When would I ask for
> all available VRS representations instead of a single preferred one?

The response should describe HGVS, gnomAD VCF, and free-text inputs.
Both tools perform fully-justified allele normalization. `to_vrs` does not perform
liftover or make inferences; `normalize` uses upstream GRCh38 liftover and a
priority transcript and may make inferences about the query.

### Get all available representations

> Show me all the VRS representations for `BRAF V600E`.

The response should include multiple VRS variations.

### Get a preferred representation

> What is the preferred VRS representation for `BRAF V600E`?

The response should include a single VRS variation.
