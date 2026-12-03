"""Promote an SPE action line to a child procedure."""

import argparse
from collections.abc import Iterator
from pathlib import Path
import re
from shutil import copymode

from spe import Action, ForEach, If, LINK, While, SOURCE_LIMIT, parse, project_path, read_source


def actions(statements) -> Iterator[Action]:
    for statement in statements:
        if isinstance(statement, Action):
            yield statement
        elif isinstance(statement, (ForEach, If, While)):
            yield from actions(statement.body)
            if isinstance(statement, If):
                for branch in statement.or_branches:
                    yield from actions(branch.body)
                if statement.otherwise:
                    yield from actions(statement.otherwise.body)


def define_routine(parent: Path, line: int, body: str | None = None) -> Path:
    """Define the selected action and return the new child file's path."""
    parent = Path(parent).resolve()
    if parent.suffix != ".spe":
        raise ValueError("Select a .spe file.")
    original = read_source(parent)
    source = original.decode("utf-8")
    document = parse(source, base_dir=parent.parent)
    action = next((step for step in actions(document.body) if step.line == line), None)
    if action is None:
        raise ValueError(f"Line {line} must be an action.")
    updated = original
    target = action.target
    if target is None:
        slug = re.sub(r"[^\w]+", "-", action.text.casefold())[:50].strip("-") or "step"
        target = f"{parent.stem}/{line}-{slug}.spe"
        link = f"[{action.text}]({target})"
        if not LINK.fullmatch(link) or target != target.strip():
            raise ValueError("This action or filename cannot be represented as an SPE link.")
        lines = source.split("\n")
        lines[line - 1] = lines[line - 1].replace(action.text, link, 1)
        updated = "\n".join(lines).encode("utf-8")

    root = Path.cwd() if parent.is_relative_to(Path.cwd()) else parent.parent
    child = project_path(root, str(parent.parent.relative_to(root) / target))
    if body is None:
        body = action.text + "\n"
    content = body.encode("utf-8")
    if max(len(updated), len(content)) > SOURCE_LIMIT:
        raise ValueError("Source exceeds 1 MiB.")
    parse(body, base_dir=child.parent)
    # Exclusive staging serializes promotions of different actions in the same parent.
    staged = parent.with_name("." + parent.name + ".promoting")
    lock = staged.open("xb")
    replaced = False
    try:
        with lock:
            if read_source(parent) != original:
                raise ValueError("The parent changed. Select the action again.")
            if updated != original:
                lock.write(updated)
        if updated != original:
            copymode(parent, staged)
        child.parent.mkdir(parents=True, exist_ok=True)
        output = child.open("xb")
        try:
            with output:
                output.write(content)
            if updated != original:
                staged.replace(parent)
                replaced = True
        except BaseException:
            child.unlink()
            raise
    finally:
        if not replaced:
            staged.unlink()
    return child


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("line", type=int, nargs="?", help="action line to define (omit to list actions)")
    parser.add_argument("--body", help="SPE source for the new child (defaults to the selected action)")
    args = parser.parse_args()
    try:
        if args.line is None:
            if args.body is not None:
                parser.error("--body requires a line")
            document = parse(read_source(args.parent).decode("utf-8"), base_dir=args.parent.parent)
            for action in actions(document.body):
                if not action.target or not (args.parent.parent / action.target).is_file():
                    print(f"{action.line:4}  {action.text}")
        else:
            print(define_routine(args.parent, args.line, args.body))
    except (ValueError, OSError, OverflowError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
