Use Datadog metric query syntax documented at https://docs.datadoghq.com/dashboards/querying/ and https://docs.datadoghq.com/metrics/advanced-filtering/.

Return one Datadog metric query expression on one line. Do not return Markdown, explanation, alternatives, formulas, or comments. Preserve every requested aggregation, scope, grouping, function, and rollup.

## Benchmark world contract

These tasks execute the returned query against a fixed Datadog telemetry world. Use the exact tag keys and values described here. Do not invent generic tags such as `scope`, `environment`, or `region`.

- "production" and "production scopes" mean `env:prod`.
- "staging" and "staging scopes" mean `env:staging`.
- "EU production scopes" mean both `env:prod` and `datacenter:eu*`.
- "US production scopes" mean both `env:prod` and `datacenter:us*`.
- "all scopes" means `*`.
- "scopes with a `<tag>` tag" means `<tag>:*`.
- "tags beginning with `<prefix>`" means `<tag>:<prefix>*`.
- "tags ending in `<suffix>`" means `<tag>:*<suffix>`.
- Multiple scope filters are conjunctions. Canonical form uses commas, such as `{env:prod,service:*}`. `AND` is also a conjunction, but comma form is preferred.
- Wildcards use `*`. Do not quote tag values.
- Grouping tags are comma-separated inside `by {...}`.

The world includes these metric names and tag keys:

- `system.cpu.user`: `service`, `host`, `core`, `env`, `datacenter`
- `system.net.bytes_rcvd`: `service`, `host`, `interface`, `env`, `datacenter`
- `kubernetes.memory.usage_pct`: `service`, `pod`, `cluster`, `env`
- `kubernetes.pods.running`: `service`, `kube_deployment`, `kube_namespace`, `cluster`, `datacenter`, `env`
- `kubernetes.containers.restarts`: `service`, `kube_deployment`, `kube_namespace`, `cluster`, `datacenter`, `env`
- `trace.grpc.server.hits`: `service`, `endpoint`, `env`, `datacenter`
- `trace.http.request.hits`: `service`, `endpoint`, `status_code`, `env`
- `kafka.lag.partition.time_lag.ingestion`: `consumer_group`, `topic`, `partition`, `datacenter`, `env`
- `postgresql.replication_delay`: `service`, `dbclusteridentifier`, `host`, `datacenter`, `env`
- `redis.mem.used`: `cache`, `redis_host`, `datacenter`, `env`

Known world values include:

- Treat these exact values as part of the task contract.
- Environment values: `prod`, `staging`
- Datacenter values: `us1.prod.example`, `us3.prod.example`, `eu1.prod.example`
- HTTP status codes include `200` and `503`
- gRPC endpoint values include `create`, `read`, `update`
- HTTP endpoint values include `/checkout`, `/items`, `/search`
- Kafka consumer groups use values such as `group-0`; topics use values such as `topic-0`; partitions are string values such as `0`
- PostgreSQL services begin with `postgres-`
- Canary services end with `-canary`

## Query grammar

Build queries in this order:

`<space_aggregator>:<metric>{<scope_filters>} by {<grouping_tags>}<functions>`

The `by {...}` clause is optional only when no grouping is requested. Supported space aggregators are:

- `avg:` for average across matching series at each timestamp
- `sum:` for sum across matching series at each timestamp
- `min:` for minimum across matching series at each timestamp
- `max:` for maximum across matching series at each timestamp
- `count:` for number of matching series at each timestamp

Use `count:` when the task asks for a counted metric or series count. Do not replace `count:` with `sum:` plus `.as_count()`. `.as_count()` is not part of this benchmark contract.

Supported functions are:

- `.as_rate()` to convert each aggregated point to a per-second rate
- `.rollup(avg, 300)` for a five-minute average rollup
- `.rollup(sum, 300)` for a five-minute sum rollup
- `.rollup(min, 300)` for a five-minute minimum rollup
- `.rollup(max, 300)` for a five-minute maximum rollup
- `.rollup(count, 300)` for a five-minute count rollup

When both rate conversion and rollup are requested, write `.as_rate()` before `.rollup(...)`.

The space aggregator before the metric and the time rollup aggregator are independent. Keep both exactly as requested. For example:

- "average metric with a five-minute maximum rollup" means `avg:<metric>{...}.rollup(max, 300)`.
- "summed metric converted to a rate with a five-minute average rollup" means `sum:<metric>{...}.as_rate().rollup(avg, 300)`.
- "counted metric with a five-minute sum rollup" means `count:<metric>{...}.rollup(sum, 300)`.

## Canonical examples

These examples demonstrate syntax and world vocabulary:

- Average CPU across all scopes by host:
  `avg:system.cpu.user{*} by {host}`
- Maximum production CPU for series carrying a service tag, grouped by service:
  `max:system.cpu.user{env:prod,service:*} by {service}`
- Count production CPU series by service with a five-minute sum rollup:
  `count:system.cpu.user{env:prod,service:*} by {service}.rollup(sum, 300)`
- Sum production network bytes by host, convert to rate, then average into five-minute buckets:
  `sum:system.net.bytes_rcvd{env:prod} by {host}.as_rate().rollup(avg, 300)`
- Sum production HTTP 5xx hits by service and endpoint as a rate:
  `sum:trace.http.request.hits{env:prod,status_code:5*} by {service,endpoint}.as_rate()`
- Average EU production Kafka lag by consumer group and partition:
  `avg:kafka.lag.partition.time_lag.ingestion{env:prod,datacenter:eu*} by {consumer_group,partition}`
- Maximum production PostgreSQL replication delay for PostgreSQL services by cluster and host:
  `max:postgresql.replication_delay{env:prod,service:postgres-*} by {dbclusteridentifier,host}`
- Maximum canary restart count by service:
  `max:kubernetes.containers.restarts{service:*-canary} by {service}`

## Final self-check

Before returning the one-line query, verify all of the following:

1. Metric name is copied exactly from task.
2. Prefix aggregator matches requested cross-series aggregation.
3. Production uses `env:prod`, staging uses `env:staging`, and EU/US uses `datacenter` wildcard when requested.
4. Scope filters use real world tag keys and conjunctive comma syntax.
5. Every requested grouping tag appears in `by {...}` and no unrequested grouping is added.
6. `.as_rate()` is present only when rate conversion is requested.
7. `.rollup(...)` uses requested aggregator and `300` seconds for five minutes.
8. Output is exactly one query expression on one line.
