# Configuration, trust, and privacy

This page is the operator contract for `gitlab-api`. Package-specific endpoint,
authentication, tool-toggle, and model settings remain documented in the
repository README and the installed command's `--help` output. Runtime values
must be injected by the launcher; they do not belong in source, packaged skill
content, traces, or generated reports.

## Capability configuration

The current capability surface is defined by three versioned artifacts:

- the typed MCP tools described in the README and `docs/usage.md`;
- the compact canonical skill plus any specialist `WORKFLOW.md` procedures;
- `connector_manifest.yml` and its ontology, mappings, shapes, fixtures,
  migrations, tool-schema fingerprints, and certification metadata.

Treat those artifacts as a unit during release and deployment. Do not enable a
skill whose certification or tool-schema fingerprint does not match the
installed package. Use the compact/intent-oriented tool surface for delegated
agents; expose verbose per-operation tools only for compatibility or debugging.

## GitLab connection settings

| Setting | Default | Meaning |
|---|---|---|
| `GITLAB_URL` | `https://gitlab.com` | Base URL of the GitLab instance. |
| `GITLAB_TOKEN` | unset | Personal, project or group access token. |
| `GITLAB_TLS_PROFILE` | unset | Optional named TLS profile; certificate verification stays mandatory. |
| `GITLAB_REQUEST_TIMEOUT` | `30` | Seconds every GitLab REST call may take. |
| `GITLAB_INSTANCES` | unset | JSON list of named GitLab instances (see below). |

### Several GitLab instances

When `GITLAB_INSTANCES` is set, the connector is multi-tenant. It is a JSON list
and each entry has a `url` plus optional `name` (defaults to the host of the
URL), `token` and `tls_profile`:

```json
[
  {"name": "main", "url": "https://gitlab.example.com", "token": "<token>"},
  {"name": "other", "url": "https://gitlab.example.org", "tls_profile": "<profile>"}
]
```

`get_client(instance="main")` selects an instance by name, a bare URL is also
accepted, and an unset instance resolves to the first configured one. The token
resolves from the instance entry, then `GITLAB_TOKEN`. Naming an instance that
is not configured is an error. When `GITLAB_INSTANCES` is empty the connector
uses `GITLAB_URL` and `GITLAB_TOKEN`; a single-host instance is only listed
when a token is set.

The tools `gitlab_instances_list` and `gitlab_instances_get` show the
configured instances (name, URL, whether a token and a TLS profile are set)
and never return tokens. Both are filtered to the instances the calling
identity is entitled to; a caller who names an instance they are not entitled
to is denied.

### Token delegation

Instead of a fixed token, the connector can exchange the verified caller's
token for a downstream GitLab token (OIDC token exchange, RFC 8693). Enable it
with `ENABLE_DELEGATION`; the exchange endpoint, client and audience come from
the shared delegation settings (`OIDC_TOKEN_URL`, `OIDC_CLIENT_ID`,
`OIDC_CLIENT_SECRET_REF`, `AUDIENCE`, `DELEGATED_SCOPES`). A request with no
verified caller token fails with a login-required error rather than falling
back to the fixed token.

## Runtime values and secrets

- Supply service endpoints, tenant identifiers, credentials, and model keys
  through environment variables or a mounted secret provider.
- Use non-personal agent aliases and opaque tenant/correlation identifiers.
- Keep developer directories, workstation names, and deployment hostnames out
  of checked-in configuration.
- Bind network transports to an explicitly chosen interface and require the
  deployment's MCP authentication policy before accepting remote traffic.
- Enable optional agent, embedding, evolution, or observability features only
  when their dependencies and backends are configured and healthy.

The checked-in examples use `localhost` for loopback-only development and
`example.invalid` for replaceable network endpoints. Neither value is a
production default.

## TLS trust

Certificate verification is required. For a private certificate authority,
mount a PEM bundle containing the required intermediate and root certificates,
then configure the client environment with `SSL_CERT_FILE` and, for
Requests-compatible clients, `REQUESTS_CA_BUNDLE`. When `uvx` must use the
native platform trust store while resolving packages, set `UV_NATIVE_TLS=true`.

Do not disable verification to work around an incomplete server chain. Keep CA
bundle locations environment-configured and stable for the runtime; never embed
a workstation path or certificate material in MCP configuration.

## Privacy and data governance

The default observability posture is metadata-only. Do not persist prompts,
message bodies, tool inputs/results, document content, raw traces, credentials,
local paths, hostnames, or personal identity unless an approved data contract
explicitly requires it. Keep Langfuse or OTLP content capture disabled unless a
reviewed retention and access policy authorizes it.

When connector ingestion is enabled, each change must carry tenant, ACL,
classification, retention, provenance, and checkpoint/delta metadata. Reject or
quarantine records that cannot satisfy that contract; never silently widen a
tenant scope. Logs and reports should contain counts, status, and opaque
references only.

## Deployment verification

1. Validate the capability bundle and skill metadata against the installed tool
   schemas.
2. Confirm required secrets are present without printing their values.
3. Check the complete TLS chain with certificate verification enabled.
4. Exercise health/readiness and one least-privilege read operation.
5. Confirm traces arrive under the expected opaque tenant/run identifiers and
   contain no captured content.
6. Record only sanitized pass/fail evidence and version identifiers.
