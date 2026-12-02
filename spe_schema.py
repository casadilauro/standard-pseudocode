"""Export an SPE record as a self-contained JSON Schema."""

import argparse
import json
from pathlib import Path

from spe import ALIASES, PRIMITIVES, ParseError, parse_modules, read_source


def json_schema(path: str | Path, symbol: str) -> dict:
    path = Path(path)
    document, modules = parse_modules(read_source(path).decode("utf-8"), base_dir=path.parent)
    records = {record.name: record for record in document.records}
    for module, imported in modules.items():
        records.update((f"{module}.{record.name}", record) for record in imported.records)

    module, _, _ = symbol.rpartition(".")
    if symbol not in records or (module and module not in {item.name for item in document.imports}):
        raise ValueError(f"No record named ‘{symbol}’ in {path.name} or its direct imports.")

    pending = [symbol]
    schemas = {}

    def member_schema(member: str, scope: str) -> dict:
        if member.startswith(("array[", "list[")):
            element = member[member.index("[") + 1:-1]
            return {"type": "array", "items": member_schema(element, scope)}
        member = ALIASES.get(member, member)
        if member in PRIMITIVES:
            return {"type": member}
        target = f"{scope}.{member}" if scope and "." not in member else member
        pending.append(target)
        return {"$ref": "#" if target == symbol else f"#/$defs/{target}"}

    while pending:
        name = pending.pop()
        if name in schemas:
            continue
        record = records[name]
        scope, _, _ = name.rpartition(".")
        properties = {}
        for field in record.fields:
            members = [member_schema(part.strip(), scope) for part in field.annotation.split("|")]
            properties[field.name] = members[0] if len(members) == 1 else {"anyOf": members}
        schemas[name] = {"title": record.name, "type": "object",
                         "properties": properties, "required": list(properties)}

    root = {"$schema": "https://json-schema.org/draft/2020-12/schema", **schemas.pop(symbol)}
    if schemas:
        root["$defs"] = schemas
    return root


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("file", type=Path)
    cli.add_argument("record", help="Local or directly imported record name")
    args = cli.parse_args()
    try:
        print(json.dumps(json_schema(args.file, args.record), indent=2))
    except ParseError as error:
        cli.exit(1, f"{args.file}:{error.line}:{error.column}: {error}\n")
    except (OSError, ValueError, OverflowError) as error:
        cli.exit(1, f"{error}\n")
