#!/usr/bin/env python3
"""Stdlib validator for the JSON Schema subset used by bench/schema/*.json, plus a foreign-key check.

Supported keywords (anything else in a schema is a SchemaError, so a schema can't silently rely on a
keyword this validator ignores):
  type, properties, required, additionalProperties, items, enum, const, minimum, maximum,
  exclusiveMinimum, exclusiveMaximum, minLength, maxLength, pattern, format (date, date-time, email),
  $ref (local "#/..."), $defs, anyOf, oneOf, allOf, minItems, maxItems, uniqueItems.
Annotations ignored: $schema, $id, title, description, $comment, default, examples, x-* (x-ref is read
by check_refs).

Usage:
  python3 bench/gen/validate.py --schema bench/schema/world.v1.json bench/fixtures/tiny/world.json [--refs]
Prints {"ok": bool, "errors": [...]} and exits 0 when valid, 1 when not, 2 on a schema/usage error.
"""
import argparse
import datetime
import json
import re
import sys

ANNOTATIONS = {"$schema", "$id", "title", "description", "$comment", "default", "examples"}
SUPPORTED = {"type", "properties", "required", "additionalProperties", "items", "enum", "const", "minimum",
             "maximum", "exclusiveMinimum", "exclusiveMaximum", "minLength", "maxLength", "pattern", "format",
             "$ref", "$defs", "anyOf", "oneOf", "allOf", "minItems", "maxItems", "uniqueItems"}
FORMATS = {"date", "date-time", "email"}
TYPES = {"object", "array", "string", "number", "integer", "boolean", "null"}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MAX_ERRORS = 200

# Collection -> key field for foreign keys (default "id").
KEY_FIELD = {"products": "sku", "price_rules": "name"}


class SchemaError(Exception):
    pass


def _pointer_get(doc, pointer):
    if pointer in ("", "#"):
        return doc
    if pointer.startswith("#"):
        pointer = pointer[1:]
    cur = doc
    for part in pointer.lstrip("/").split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        if isinstance(cur, list):
            cur = cur[int(part)]
        else:
            cur = cur[part]
    return cur


def check_schema(schema, root=None, path="#"):
    """Raise SchemaError on any unsupported keyword, bad type name, bad format or dangling $ref."""
    root = schema if root is None else root
    if isinstance(schema, bool):
        return
    if not isinstance(schema, dict):
        raise SchemaError(f"{path}: schema must be an object or boolean")
    for k, v in schema.items():
        if k in ANNOTATIONS or k.startswith("x-"):
            continue
        if k not in SUPPORTED:
            raise SchemaError(f"{path}: unsupported keyword {k!r}")
    t = schema.get("type")
    if t is not None:
        for name in (t if isinstance(t, list) else [t]):
            if name not in TYPES:
                raise SchemaError(f"{path}: unknown type {name!r}")
    if "format" in schema and schema["format"] not in FORMATS:
        raise SchemaError(f"{path}: unsupported format {schema['format']!r}")
    if "pattern" in schema:
        re.compile(schema["pattern"])
    if "$ref" in schema:
        try:
            _pointer_get(root, schema["$ref"])
        except (KeyError, IndexError, ValueError):
            raise SchemaError(f"{path}: dangling $ref {schema['$ref']!r}")
    for k in ("properties", "$defs"):
        for name, sub in sorted(schema.get(k, {}).items()):
            check_schema(sub, root, f"{path}/{k}/{name}")
    for k in ("items", "additionalProperties"):
        if k in schema and not isinstance(schema[k], bool):
            check_schema(schema[k], root, f"{path}/{k}")
    for k in ("anyOf", "oneOf", "allOf"):
        for i, sub in enumerate(schema.get(k, [])):
            check_schema(sub, root, f"{path}/{k}/{i}")


def _type_ok(value, name):
    if name == "null":
        return value is None
    if name == "boolean":
        return isinstance(value, bool)
    if name == "integer":
        return (isinstance(value, int) and not isinstance(value, bool)) or (
            isinstance(value, float) and value.is_integer())
    if name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if name == "string":
        return isinstance(value, str)
    if name == "array":
        return isinstance(value, list)
    if name == "object":
        return isinstance(value, dict)
    return False


def _format_ok(value, fmt):
    if not isinstance(value, str):
        return True
    if fmt == "date":
        if not DATE_RE.match(value):
            return False
        try:
            datetime.date.fromisoformat(value)
        except ValueError:
            return False
        return True
    if fmt == "date-time":
        if not DT_RE.match(value):
            return False
        try:
            datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return False
        return True
    if fmt == "email":
        return bool(EMAIL_RE.match(value))
    return True


def _canon(v):
    return json.dumps(v, sort_keys=True)


class Validator:
    def __init__(self, schema):
        check_schema(schema)
        self.root = schema
        self.errors = []
        self._refs = {}

    def err(self, path, msg):
        if len(self.errors) < MAX_ERRORS:
            self.errors.append(f"{path or '/'}: {msg}")

    def valid(self, value, schema):
        """True if value matches schema (no error recording)."""
        saved, self.errors = self.errors, []
        self._v(value, schema, "")
        ok = not self.errors
        self.errors = saved
        return ok

    def _v(self, value, schema, path):
        if schema is True:
            return
        if schema is False:
            self.err(path, "no value allowed here")
            return
        if "$ref" in schema:
            ref = schema["$ref"]
            target = self._refs.get(ref)
            if target is None:
                target = self._refs[ref] = _pointer_get(self.root, ref)
            self._v(value, target, path)
        t = schema.get("type")
        if t is not None:
            names = t if isinstance(t, list) else [t]
            if not any(_type_ok(value, n) for n in names):
                self.err(path, f"expected type {t}, got {type(value).__name__}")
                return
        if "const" in schema and _canon(value) != _canon(schema["const"]):
            self.err(path, f"must equal {schema['const']!r}")
        if "enum" in schema and not (value in schema["enum"] if isinstance(value, str) else
                                     _canon(value) in {_canon(e) for e in schema["enum"]}):
            self.err(path, f"{value!r} not in enum {schema['enum']}")
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if "minimum" in schema and value < schema["minimum"]:
                self.err(path, f"{value} < minimum {schema['minimum']}")
            if "maximum" in schema and value > schema["maximum"]:
                self.err(path, f"{value} > maximum {schema['maximum']}")
            if "exclusiveMinimum" in schema and value <= schema["exclusiveMinimum"]:
                self.err(path, f"{value} <= exclusiveMinimum {schema['exclusiveMinimum']}")
            if "exclusiveMaximum" in schema and value >= schema["exclusiveMaximum"]:
                self.err(path, f"{value} >= exclusiveMaximum {schema['exclusiveMaximum']}")
        if isinstance(value, str):
            if "minLength" in schema and len(value) < schema["minLength"]:
                self.err(path, f"shorter than {schema['minLength']}")
            if "maxLength" in schema and len(value) > schema["maxLength"]:
                self.err(path, f"longer than {schema['maxLength']}")
            if "pattern" in schema and not re.search(schema["pattern"], value):
                self.err(path, f"{value!r} does not match {schema['pattern']!r}")
            if "format" in schema and not _format_ok(value, schema["format"]):
                self.err(path, f"{value!r} is not a valid {schema['format']}")
        if isinstance(value, list):
            if "minItems" in schema and len(value) < schema["minItems"]:
                self.err(path, f"fewer than {schema['minItems']} items")
            if "maxItems" in schema and len(value) > schema["maxItems"]:
                self.err(path, f"more than {schema['maxItems']} items")
            if schema.get("uniqueItems"):
                seen = set()
                for item in value:
                    c = _canon(item)
                    if c in seen:
                        self.err(path, f"duplicate item {item!r}")
                    seen.add(c)
            if "items" in schema:
                for i, item in enumerate(value):
                    self._v(item, schema["items"], f"{path}/{i}")
        if isinstance(value, dict):
            for name in schema.get("required", []):
                if name not in value:
                    self.err(path, f"missing required property {name!r}")
            props = schema.get("properties", {})
            addl = schema.get("additionalProperties", True)
            for name in sorted(value):
                sub_path = f"{path}/{name}"
                if name in props:
                    self._v(value[name], props[name], sub_path)
                elif addl is False:
                    self.err(sub_path, "additional property not allowed")
                elif isinstance(addl, dict):
                    self._v(value[name], addl, sub_path)
        if "allOf" in schema:
            for sub in schema["allOf"]:
                self._v(value, sub, path)
        if "anyOf" in schema and not any(self.valid(value, s) for s in schema["anyOf"]):
            self.err(path, "matches none of anyOf")
        if "oneOf" in schema:
            n = sum(1 for s in schema["oneOf"] if self.valid(value, s))
            if n != 1:
                self.err(path, f"matches {n} of oneOf (needs exactly 1)")


def validate(instance, schema):
    """Return a list of error strings (empty = valid). Raises SchemaError for an unsupported schema."""
    v = Validator(schema)
    v._v(instance, schema, "")
    return v.errors


def _has_xref(schema, root, memo, stack=()):
    """True if any x-ref can be reached from this subschema (memoised; skips subtrees without one)."""
    if not isinstance(schema, dict):
        return False
    key = id(schema)
    if key in memo:
        return memo[key]
    if key in stack:
        return False
    stack = stack + (key,)
    subs = []
    if "$ref" in schema:
        subs.append(_pointer_get(root, schema["$ref"]))
    for k in ("anyOf", "oneOf", "allOf"):
        subs += schema.get(k, [])
    subs += list(schema.get("properties", {}).values())
    if isinstance(schema.get("items"), dict):
        subs.append(schema["items"])
    res = "x-ref" in schema or any(_has_xref(x, root, memo, stack) for x in subs)
    memo[key] = res
    return res


def _collect_refs(value, schema, root, path, out, memo=None):
    """Walk instance and schema together, collecting (path, collection, id) for x-ref fields."""
    if memo is None:
        memo = {}
    if not isinstance(schema, dict) or not _has_xref(schema, root, memo):
        return
    if "$ref" in schema:
        _collect_refs(value, _pointer_get(root, schema["$ref"]), root, path, out, memo)
    if "x-ref" in schema and isinstance(value, str):
        out.append((path, schema["x-ref"], value))
    for k in ("anyOf", "oneOf", "allOf"):
        for sub in schema.get(k, []):
            _collect_refs(value, sub, root, path, out, memo)
    if isinstance(value, dict):
        for name, sub in schema.get("properties", {}).items():
            if name in value:
                _collect_refs(value[name], sub, root, f"{path}/{name}", out, memo)
    if isinstance(value, list) and isinstance(schema.get("items"), dict):
        for i, item in enumerate(value):
            _collect_refs(item, schema["items"], root, f"{path}/{i}", out, memo)


def check_refs(world, schema):
    """Foreign keys resolve and keys are unique per collection. Returns a list of error strings."""
    errors = []
    index = {}
    for coll, rows in sorted(world.items()):
        if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict):
            continue
        key = KEY_FIELD.get(coll, "id")
        if key not in rows[0]:
            continue
        seen = set()
        for i, row in enumerate(rows):
            k = row.get(key)
            if k in seen:
                errors.append(f"/{coll}/{i}: duplicate {key} {k!r}")
            seen.add(k)
        index[coll] = seen
    refs = []
    _collect_refs(world, schema, schema, "", refs)
    for path, coll, value in refs:
        if value not in index.get(coll, set()):
            errors.append(f"{path}: {value!r} not found in {coll}")
    qbr = world.get("qbr")
    if isinstance(qbr, dict):
        index["qbr.claims"] = {c.get("id") for c in qbr.get("claims", [])}
    all_ids = set()
    for coll in sorted(index):
        if coll != "plants":
            all_ids |= index[coll]
    for i, plant in enumerate(world.get("plants", [])):
        for rid in plant.get("record_ids", []):
            if rid not in all_ids:
                errors.append(f"/plants/{i}/record_ids: {rid!r} not found in any collection")
    return errors[:MAX_ERRORS]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--schema", required=True)
    ap.add_argument("--refs", action="store_true", help="also check x-ref foreign keys and key uniqueness")
    ap.add_argument("instance")
    a = ap.parse_args(argv)
    try:
        with open(a.schema, encoding="utf-8") as f:
            schema = json.load(f)
        with open(a.instance, encoding="utf-8") as f:
            inst = json.load(f)
        errors = validate(inst, schema)
        if a.refs and not errors:
            errors = check_refs(inst, schema)
    except (SchemaError, OSError, json.JSONDecodeError) as e:
        print(json.dumps({"ok": False, "error": str(e)}))
        return 2
    print(json.dumps({"ok": not errors, "errors": errors}, indent=1))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
