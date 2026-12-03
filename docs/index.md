# Variation Normalizer MCP Server

**Variation normalization for AI agents.** This prototype connects a
[VICC Variation Normalizer](https://github.com/cancervariants/variation-normalization)
service to MCP-compatible hosts. Its tools let agents translate supported variant
nomenclature into [GA4GH VRS](https://vrs.ga4gh.org/en/stable/) objects and normalize
variants using the service's liftover and transcript prioritization.

## Who is this for?

- **Agent developers** building research or variant-curation workflows in an
  MCP-compatible host.
- **Researchers and curators** who need answers tied to VRS objects and
  Variation Normalizer responses.
- **Teams running Variation Normalizer** that want to offer agent access through
  defined tools.

## Get started

- [Quickstart](quickstart.md) walks through setup and agent prompts.
- [Variation Normalizer service setup](variation-normalizer-service-setup.md) explains how to start and check the HTTP API.
- [Python setup](python-setup.md) covers installation and agent connection.
- [Configuration reference](configuration.md) lists settings and defaults.
- [Contributing](contributing.md) explains development setup.
