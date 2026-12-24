# SpecGuard Compatibility Rules Catalog

Every rule emits a stable ID (`SG-<AREA>-<NNN>`), an explicit classification (`breaking`, `compatible`, `informational`, or `unknown`), and the **assumption** behind that classification.

## Path & Operation Rules

| Rule ID | Title | Classification | Assumption |
| :--- | :--- | :--- | :--- |
| `SG-OP-001` | Path or operation removed | `breaking` | Existing consumers calling this endpoint will receive 404 or 405. |
| `SG-OP-002` | Path or operation added | `compatible` | Additive endpoints do not affect existing consumers. |
| `SG-OP-003` | Path parameter renamed | `unknown` | HTTP routing treats both templates equivalently, but generated SDKs and OpenAPI-bound clients often bind parameter names. |
| `SG-OP-004` | Operation deprecation status changed | `informational` | Deprecation metadata does not change runtime request handling. |
| `SG-OP-005` | Operation documentation changed | `informational` | Documentation text changes do not alter wire compatibility. |

## Parameter Rules

| Rule ID | Title | Classification | Assumption |
| :--- | :--- | :--- | :--- |
| `SG-PARAM-001` | Required parameter added or made required | `breaking` | Existing clients that omit the parameter will receive 422/400. |
| `SG-PARAM-002` | Parameter removed | `breaking` | Existing clients sending this parameter may rely on its filtering or routing behavior. |
| `SG-PARAM-003` | Optional parameter added or made optional | `compatible` | Existing clients remain valid when omitting optional parameters. |

## Schema, Request Body & Response Rules

| Rule ID | Title | Classification (Context-Aware) | Assumption |
| :--- | :--- | :--- | :--- |
| `SG-SCHEMA-001` | Property removed | `breaking` | Consumers reading a response field may break; clients sending a removed request field may lose behavior or fail strict validation. |
| `SG-SCHEMA-002` | Property requiredness changed | Request → required: `breaking`; response → optional: `breaking`; otherwise: `compatible` | Newly required request fields break omitting clients; optional response fields may break consumers expecting presence. |
| `SG-SCHEMA-003` | Property added | Request (required): `breaking`; request (optional): `compatible`; response: `compatible`; other: `unknown` | Omitted optional request fields remain valid; tolerant consumers ignore unknown response fields unless strict `additionalProperties: false` applies. |
| `SG-SCHEMA-004` | Schema type changed | `breaking` | Existing clients and servers expect the previous JSON type. |
| `SG-SCHEMA-005` | Nullability changed | Request → non-null: `breaking` / nullable: `compatible`; response → nullable: `breaking` / non-null: `compatible`; parameter: `unknown` | Request narrowing rejects `null`; response widening risks null errors in clients. |
| `SG-SCHEMA-006` | Enum values changed | Removed: `breaking`; added in request: `compatible`; added in response/other: `unknown` | Removing an enum value breaks callers/consumers; adding a response enum value may break exhaustive client switches. |
| `SG-SCHEMA-007` | `additionalProperties` changed | Request tightened to `false`: `breaking`; otherwise: `unknown` | OpenAPI omits `additionalProperties` by default (extra keys allowed). Tightening to `false` on requests rejects previously accepted payloads. |
| `SG-SCHEMA-008` | Request/response envelope changed | Removed / body became required: `breaking`; added / body became optional: `compatible` | Depends on required body, accepted media types, and expected response status codes. |
| `SG-SCHEMA-009` | Bounded analysis / external `$ref` | `unknown` | Static comparison cannot prove compatibility beyond a cyclic, depth-limited (`DEFAULT_MAX_REF_DEPTH = 32`), or external `$ref` boundary. |
