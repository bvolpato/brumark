"""Execute Datadog queries against task-local hydrated worlds."""

from __future__ import annotations

import fnmatch
import json
import math
import re
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Mapping, Tuple

import duckdb
import sqlglot
import yaml
from sqlglot import exp

from ..datadog_worlds import materialize_world
from ..problem_loader import Problem


_METRIC_QUERY_RE = re.compile(
    r"^(?P<aggregator>avg|sum|min|max|count):"
    r"(?P<metric>[A-Za-z0-9_.-]+)"
    r"\{(?P<scope>[^}]*)\}"
    r"(?:\s+by\s+\{(?P<group_by>[^}]*)\})?"
    r"(?P<functions>(?:\.[A-Za-z_][A-Za-z0-9_]*\([^)]*\))*)$",
    re.IGNORECASE,
)
_METRIC_FUNCTION_RE = re.compile(
    r"\.(?P<name>[A-Za-z_][A-Za-z0-9_]*)\((?P<args>[^)]*)\)"
)
_JSON_ARROW_RE = re.compile(
    r"\b(?P<value>[A-Za-z_][A-Za-z0-9_.]*)\s*->\s*'(?P<path>[^']+)'"
)
_WITHIN_GROUP_PERCENTILE_RE = re.compile(
    r"APPROX_PERCENTILE\(\s*(?P<percentile>[^)]+)\s*\)"
    r"\s+WITHIN\s+GROUP\s*\(\s*ORDER\s+BY\s+(?P<value>[^)]+)\)",
    re.IGNORECASE,
)
_DIRECT_PERCENTILE_RE = re.compile(
    r"APPROX_PERCENTILE\(\s*(?P<value>[^,]+)\s*,\s*(?P<percentile>[^)]+)\)",
    re.IGNORECASE,
)
_TYPED_TABLE_ALIAS_RE = re.compile(
    r"\)\s+AS\s+(?:(?P<alias>[A-Za-z_][A-Za-z0-9_]*)\s*)?"
    r"\((?P<columns>(?:\s*\"?[@A-Za-z_][A-Za-z0-9_@]*\"?\s+"
    r"[A-Za-z]+(?:\(\s*\d+(?:\s*,\s*\d+)?\s*\))?\s*,?)+)\)",
    re.IGNORECASE,
)
_RELATIVE_NOW_RE = re.compile(r"^now(?:(?P<sign>[+-])(?P<count>\d+)(?P<unit>[mhd]))?$")
_UNSAFE_DUCKDB_FUNCTIONS = {
    "glob",
    "query",
    "query_table",
}
_FENCED_QUERY_RE = re.compile(
    r"\A```(?:[A-Za-z0-9_.+-]+)?[ \t]*\n(?P<query>.*?)\n?```[ \t]*\Z",
    re.DOTALL,
)
_INLINE_QUERY_RE = re.compile(r"\A`(?P<query>[^`\n]+)`\Z")


class DatadogWorldError(ValueError):
    """Raised when a world or query cannot be executed locally."""


def _quote_identifier(identifier: str) -> str:
    return f'"{identifier.replace(chr(34), chr(34) * 2)}"'


def _normalize_value(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, tuple):
        return [_normalize_value(item) for item in value]
    if isinstance(value, list):
        return [_normalize_value(item) for item in value]
    if isinstance(value, dict):
        return {
            str(key): _normalize_value(item)
            for key, item in sorted(value.items())
        }
    return value


def _values_equal(actual: Any, expected: Any) -> bool:
    if isinstance(actual, bool) or isinstance(expected, bool):
        return type(actual) is type(expected) and actual == expected
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        if isinstance(actual, float) or isinstance(expected, float):
            return math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-9)
        return actual == expected
    if isinstance(actual, dict) and isinstance(expected, dict):
        if actual.keys() != expected.keys():
            return False
        return all(_values_equal(actual[key], expected[key]) for key in actual)
    if isinstance(actual, list) and isinstance(expected, list):
        return len(actual) == len(expected) and all(
            _values_equal(actual_item, expected_item)
            for actual_item, expected_item in zip(actual, expected, strict=True)
        )
    return actual == expected


def _unordered_list_equal(actual: list[Any], expected: list[Any]) -> bool:
    if len(actual) != len(expected):
        return False

    unmatched = list(expected)
    for actual_item in actual:
        for index, expected_item in enumerate(unmatched):
            if _values_equal(actual_item, expected_item):
                unmatched.pop(index)
                break
        else:
            return False
    return True


def _results_equal(actual: Any, expected: Any, *, order_matters: bool) -> bool:
    if not order_matters and isinstance(actual, list) and isinstance(expected, list):
        return _unordered_list_equal(actual, expected)
    return _values_equal(actual, expected)


def _timestamp_value(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    match = _RELATIVE_NOW_RE.fullmatch(value)
    if not match:
        return value

    timestamp = datetime.now(timezone.utc)
    if not match.group("count"):
        return timestamp

    multipliers = {"m": 60, "h": 3600, "d": 86400}
    seconds = int(match.group("count")) * multipliers[match.group("unit")]
    if match.group("sign") == "-":
        seconds = -seconds
    return timestamp + timedelta(seconds=seconds)


def _prepare_ddsql(query: str) -> str:
    sql = query.strip()
    sql = _WITHIN_GROUP_PERCENTILE_RE.sub(
        lambda match: (
            f"quantile_cont({match.group('value')}, {match.group('percentile')})"
        ),
        sql,
    )
    sql = _DIRECT_PERCENTILE_RE.sub(
        lambda match: (
            f"quantile_cont({match.group('value')}, {match.group('percentile')})"
        ),
        sql,
    )
    sql = _JSON_ARROW_RE.sub(
        lambda match: (
            f"json_extract_string({match.group('value')}, '$.{match.group('path')}')"
        ),
        sql,
    )
    sql = _TYPED_TABLE_ALIAS_RE.sub(
        lambda match: f") AS {match.group('alias') or 'ddsql_rows'}",
        sql,
    )
    return sql


def unwrap_query_artifact(response: str) -> str:
    """Remove a Markdown code wrapper when it encloses the whole response."""
    value = response.strip()
    fenced = _FENCED_QUERY_RE.fullmatch(value)
    if fenced:
        return fenced.group("query").strip()
    inline = _INLINE_QUERY_RE.fullmatch(value)
    if inline:
        return inline.group("query").strip()
    return value


class DatadogWorld:
    """In-memory SQL and metric execution environment loaded from YAML."""

    def __init__(self, definition: Mapping[str, Any]):
        self.connection = duckdb.connect(":memory:")
        # TIMESTAMP casts use the session zone. In a local DST fold, NOW() - 1 hour
        # and NOW() cast to the same value, which makes the window empty.
        self.connection.execute("SET TimeZone = 'UTC'")
        self.metrics = definition.get("metrics", {})
        self.generation = definition.get("generation", {})
        self.table_row_counts = {
            name: len(table.get("rows", []))
            for name, table in definition.get("tables", {}).items()
        }
        self.allowed_relations: set[str] = set()
        self._hydrate_tables(definition.get("tables", {}))
        self._install_helpers()

    @classmethod
    def from_path(cls, world_path: str) -> "DatadogWorld":
        path = Path(world_path)
        if not path.exists():
            raise DatadogWorldError(f"World file does not exist: {path}")
        definition = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not isinstance(definition, Mapping):
            raise DatadogWorldError(f"World file must contain a mapping: {path}")
        try:
            return cls(materialize_world(definition))
        except ValueError as error:
            raise DatadogWorldError(str(error)) from error

    def close(self) -> None:
        self.connection.close()

    def summary(self) -> dict[str, Any]:
        metric_point_counts = {
            name: len(points) for name, points in sorted(self.metrics.items())
        }
        return {
            "profile": self.generation.get("profile"),
            "seed": self.generation.get("seed"),
            "table_rows": sum(self.table_row_counts.values()),
            "metric_points": sum(metric_point_counts.values()),
            "tables": dict(sorted(self.table_row_counts.items())),
            "metrics": metric_point_counts,
        }

    def _hydrate_tables(self, tables: Mapping[str, Any]) -> None:
        for table_name, table in tables.items():
            columns = table.get("columns", {})
            rows = table.get("rows", [])
            if not columns:
                raise DatadogWorldError(f"Table {table_name} has no columns")

            if "." in table_name:
                schema_name, relation_name = table_name.split(".", 1)
                self.connection.execute(
                    f"CREATE SCHEMA IF NOT EXISTS {_quote_identifier(schema_name)}"
                )
                qualified_name = (
                    f"{_quote_identifier(schema_name)}.{_quote_identifier(relation_name)}"
                )
            else:
                qualified_name = _quote_identifier(table_name)
            if not table_name.startswith("_world_"):
                self.allowed_relations.add(table_name.lower())

            column_sql = ", ".join(
                f"{_quote_identifier(name)} {column_type}"
                for name, column_type in columns.items()
            )
            self.connection.execute(f"CREATE TABLE {qualified_name} ({column_sql})")

            if not rows:
                continue
            values = [
                [
                    self._database_value(row.get(column), column_type)
                    for column, column_type in columns.items()
                ]
                for row in rows
            ]
            placeholders = ", ".join("?" for _ in columns)
            self.connection.executemany(
                f"INSERT INTO {qualified_name} VALUES ({placeholders})", values
            )

    @staticmethod
    def _database_value(value: Any, column_type: str) -> Any:
        if column_type.upper() == "JSON" and value is not None:
            return json.dumps(value)
        if column_type.upper().startswith("TIMESTAMP"):
            return _timestamp_value(value)
        return value

    def _install_helpers(self) -> None:
        self.connection.execute(
            """
            CREATE MACRO json_extract_path_text(value, path) AS
                json_extract_string(value, '$.' || path)
            """
        )
        self.connection.execute("CREATE SCHEMA IF NOT EXISTS dd")
        if self._table_exists("_world_dd_logs"):
            self.connection.execute(
                """
                CREATE MACRO dd.logs(columns, filter, from_timestamp, to_timestamp) AS TABLE
                SELECT *
                FROM _world_dd_logs
                WHERE timestamp >= from_timestamp
                  AND timestamp <= to_timestamp
                  AND (filter <> 'status:error' OR status = 'error')
                """
            )
        if self._table_exists("_world_dd_spans"):
            self.connection.execute(
                """
                CREATE MACRO dd.spans(columns, filter, from_timestamp, to_timestamp) AS TABLE
                SELECT *
                FROM _world_dd_spans
                WHERE timestamp >= from_timestamp
                  AND timestamp <= to_timestamp
                  AND (filter <> 'service:*' OR service IS NOT NULL)
                """
            )

    def _table_exists(self, table_name: str) -> bool:
        return bool(
            self.connection.execute(
                """
                SELECT 1
                FROM information_schema.tables
                WHERE table_schema = 'main' AND table_name = ?
                """,
                [table_name],
            ).fetchone()
        )

    def execute_ddsql(self, query: str) -> list[dict[str, Any]]:
        sql = _prepare_ddsql(query)
        try:
            statements = sqlglot.parse(sql, read="duckdb")
        except sqlglot.errors.ParseError as error:
            raise DatadogWorldError(f"Could not parse DDSQL: {error}") from error
        if len(statements) != 1 or not isinstance(statements[0], (exp.Select, exp.Union)):
            raise DatadogWorldError("DDSQL must contain one read-only SELECT statement")
        self._validate_relations(statements[0])

        try:
            cursor = self.connection.execute(sql)
        except duckdb.Error as error:
            raise DatadogWorldError(f"Could not execute DDSQL: {error}") from error

        columns = [description[0] for description in cursor.description]
        return [
            {
                column: _normalize_value(value)
                for column, value in zip(columns, row, strict=True)
            }
            for row in cursor.fetchall()
        ]

    def _validate_relations(self, statement: exp.Expression) -> None:
        cte_names = {
            cte.alias_or_name.lower() for cte in statement.find_all(exp.CTE)
        }
        for function in statement.find_all(exp.Anonymous):
            name = function.name.lower()
            if (
                name.startswith("read_")
                or name.endswith("_scan")
                or name in _UNSAFE_DUCKDB_FUNCTIONS
            ):
                raise DatadogWorldError(f"DDSQL function is not allowed: {name}")

        for table in statement.find_all(exp.Table):
            if table.catalog:
                raise DatadogWorldError(
                    f"DDSQL catalog is not allowed: {table.catalog}"
                )
            if isinstance(table.this, exp.Anonymous):
                relation = f"{table.db}.{table.this.name}".lower()
                if relation not in {"dd.logs", "dd.spans"}:
                    raise DatadogWorldError(
                        f"DDSQL table function is not allowed: {relation}"
                    )
                continue

            relation = (
                f"{table.db}.{table.name}" if table.db else table.name
            ).lower()
            if relation not in self.allowed_relations and relation not in cte_names:
                raise DatadogWorldError(f"DDSQL relation is not allowed: {relation}")

    def execute_metrics(self, query: str) -> list[dict[str, Any]]:
        match = _METRIC_QUERY_RE.fullmatch(query.strip())
        if not match:
            raise DatadogWorldError("Could not parse Datadog metric query")

        metric_name = match.group("metric")
        series = self.metrics.get(metric_name)
        if series is None:
            raise DatadogWorldError(f"Unknown metric: {metric_name}")

        filters = self._parse_scope(match.group("scope"))
        group_by = [
            tag.strip()
            for tag in (match.group("group_by") or "").split(",")
            if tag.strip()
        ]
        grouped: dict[tuple[Any, ...], dict[int, list[float]]] = defaultdict(
            lambda: defaultdict(list)
        )
        for point in series:
            tags = point.get("tags", {})
            if self._matches_scope(tags, filters):
                key = tuple(tags.get(tag) for tag in group_by)
                grouped[key][int(point["timestamp"])].append(float(point["value"]))

        results = []
        for key, points in grouped.items():
            values = [
                [timestamp, self._aggregate(match.group("aggregator"), samples)]
                for timestamp, samples in sorted(points.items())
            ]
            for function, args in self._parse_metric_functions(
                match.group("functions")
            ):
                if function == "as_rate":
                    values = self._as_rate(values)
                elif function == "rollup":
                    values = self._rollup(values, args[0], int(args[1]))
            results.append(
                {
                    "tags": dict(zip(group_by, key, strict=True)),
                    "points": values,
                }
            )
        return sorted(results, key=lambda item: json.dumps(item["tags"], sort_keys=True))

    @staticmethod
    def _parse_metric_functions(functions: str) -> list[tuple[str, list[str]]]:
        parsed = []
        position = 0
        for match in _METRIC_FUNCTION_RE.finditer(functions):
            if match.start() != position:
                raise DatadogWorldError("Could not parse Datadog metric query functions")
            name = match.group("name").lower()
            args = [
                argument.strip()
                for argument in match.group("args").split(",")
                if argument.strip()
            ]
            if name == "as_rate" and args:
                raise DatadogWorldError("as_rate() does not accept arguments")
            if name == "rollup" and (
                len(args) != 2
                or args[0].lower() not in {"avg", "sum", "min", "max", "count"}
                or not args[1].isdigit()
                or int(args[1]) <= 0
            ):
                raise DatadogWorldError(
                    "rollup() requires an aggregator and positive interval"
                )
            if name not in {"as_rate", "rollup"}:
                raise DatadogWorldError(f"Unsupported metric query function: {name}")
            parsed.append((name, args))
            position = match.end()
        if position != len(functions):
            raise DatadogWorldError("Could not parse Datadog metric query functions")
        return parsed

    @staticmethod
    def _parse_scope(scope: str) -> list[tuple[str, str]]:
        if scope.strip() == "*":
            return []
        filters = []
        for item in re.split(r"\s*,\s*|\s+AND\s+", scope, flags=re.IGNORECASE):
            if ":" not in item:
                raise DatadogWorldError(f"Invalid metric scope filter: {item}")
            key, value = item.split(":", 1)
            filters.append((key.strip(), value.strip()))
        return filters

    @staticmethod
    def _matches_scope(tags: Mapping[str, Any], filters: list[tuple[str, str]]) -> bool:
        return all(
            key in tags and fnmatch.fnmatchcase(str(tags[key]), pattern)
            for key, pattern in filters
        )

    @staticmethod
    def _aggregate(aggregator: str, values: list[float]) -> float:
        if aggregator.lower() == "avg":
            return sum(values) / len(values)
        if aggregator.lower() == "sum":
            return sum(values)
        if aggregator.lower() == "min":
            return min(values)
        if aggregator.lower() == "max":
            return max(values)
        return float(len(values))

    @staticmethod
    def _as_rate(points: list[list[float]]) -> list[list[float]]:
        if not points:
            return points
        interval = points[1][0] - points[0][0] if len(points) > 1 else 60
        if interval <= 0:
            raise DatadogWorldError("Metric timestamps must increase for as_rate()")
        return [[timestamp, value / interval] for timestamp, value in points]

    @classmethod
    def _rollup(
        cls, points: list[list[float]], aggregator: str, interval: int
    ) -> list[list[float]]:
        buckets: dict[int, list[float]] = defaultdict(list)
        for timestamp, value in points:
            buckets[int(timestamp) // interval * interval].append(value)
        return [
            [timestamp, cls._aggregate(aggregator, values)]
            for timestamp, values in sorted(buckets.items())
        ]


class DatadogQueryEvaluator:
    """Compare query results instead of query text."""

    def get_system_prompt(self, problem: Problem = None) -> str:
        if problem is None or problem.query_kind != "ddsql":
            return "Return only the requested Datadog query artifact."

        return (
            "Return only one read-only DDSQL SELECT query, with no explanation. "
            "A Markdown code wrapper is tolerated.\n"
            "For dd.logs(...) and dd.spans(...), use named arguments exactly in "
            "this form:\n"
            "columns => ARRAY['...'], filter => '...', "
            "from_timestamp => ..., to_timestamp => ...\n"
            "Do not use from =>, to =>, query =>, or positional column arguments. "
            "from and to are reserved SQL keywords.\n"
            "After dd.logs(...) or dd.spans(...), declare returned column names "
            "and types in the same order using AS (...) or AS alias(...)."
        )

    def evaluate(
        self, problem: Problem, response: str
    ) -> Tuple[bool, str, float, dict[str, Any]]:
        metadata = problem.metadata or {}
        order_matters = bool(metadata.get("result_order_matters", False))
        candidate_query = unwrap_query_artifact(response)
        artifact = {
            "query_kind": problem.query_kind,
            "candidate_query": candidate_query,
            "raw_candidate_query": response.strip(),
            "reference_query": (problem.solution or "").strip(),
            "expected_result": _normalize_value(problem.expected_result),
            "actual_result": None,
            "result_order_matters": order_matters,
        }
        if not problem.solution:
            return False, "No expected query defined", 0.0, artifact
        if not problem.world_path:
            return False, "No Datadog world defined", 0.0, artifact
        if problem.query_kind not in {"ddsql", "metrics"}:
            return (
                False,
                f"Unsupported Datadog query kind: {problem.query_kind}",
                0.0,
                artifact,
            )
        if problem.expected_result is None:
            return False, "No declared expected result defined", 0.0, artifact

        try:
            world = DatadogWorld.from_path(problem.world_path)
        except DatadogWorldError as error:
            return False, str(error), 0.0, artifact
        try:
            artifact["world"] = world.summary()
            execute = (
                world.execute_ddsql
                if problem.query_kind == "ddsql"
                else world.execute_metrics
            )
            try:
                reference_result = execute(problem.solution)
            except DatadogWorldError as error:
                return False, f"Expected query failed: {error}", 0.0, artifact
            artifact["reference_result"] = reference_result
            expected = _normalize_value(problem.expected_result)
            if not _results_equal(
                reference_result, expected, order_matters=order_matters
            ):
                return (
                    False,
                    "Reference query result did not match declared expected result",
                    0.0,
                    artifact,
                )
            try:
                actual = execute(candidate_query)
            except DatadogWorldError as error:
                artifact["execution_error"] = str(error)
                return False, str(error), 0.0, artifact
            artifact["actual_result"] = actual
        finally:
            world.close()

        if _results_equal(actual, expected, order_matters=order_matters):
            return True, "", 1.0, artifact
        return (
            False,
            f"Query results did not match expected result:\n"
            f"expected={expected!r}\nactual={actual!r}",
            0.0,
            artifact,
        )
