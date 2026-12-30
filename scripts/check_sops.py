#!/usr/bin/env python3
"""Check that secrets are encrypted before they reach Git.

Two rules:
1. Every value in a `*.sops.yaml` file must be encrypted by SOPS. Only the
   metadata of a Kubernetes manifest may stay readable.
2. A Kubernetes Secret may only live in a `*.sops.yaml` file.

The values are checked one by one, because SOPS metadata alone does not prove
that a value added later by hand was encrypted too.
"""

import re
import sys

import yaml

# `.sops.yaml` itself is the SOPS configuration, not an encrypted file.
SOPS_FILE = re.compile(r"[^/]\.sops\.ya?ml$")
ENCRYPTED = re.compile(r"^ENC\[AES256_GCM,data:.+,iv:.+,tag:.+,type:\w+\]$")
SECRET_FIELDS = ("data", "stringData")


class Loader(yaml.SafeLoader):
    """Accept custom tags such as `!vault`, which SafeLoader rejects."""


Loader.add_multi_constructor("!", lambda loader, suffix, node: None)


def plain_values(value, path):
    """Yield the path of every value that is not encrypted."""
    if isinstance(value, dict):
        for key, child in value.items():
            yield from plain_values(child, f"{path}.{key}" if path else str(key))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from plain_values(child, f"{path}[{index}]")
    elif value is not None and value != "":
        # SOPS leaves empty values as they are.
        if not (isinstance(value, str) and ENCRYPTED.match(value)):
            yield path


def is_manifest(document):
    return "apiVersion" in document and "kind" in document


def check(filename):
    try:
        with open(filename, encoding="utf-8") as handle:
            documents = [d for d in yaml.load_all(handle, Loader) if d is not None]
    except yaml.YAMLError as error:
        # The message can quote the file, so only report the position.
        mark = getattr(error, "problem_mark", None)
        yield f"is not valid YAML (line {mark.line + 1})" if mark else "is not valid YAML"
        return

    if not SOPS_FILE.search(filename):
        for document in documents:
            if isinstance(document, dict) and is_manifest(document):
                items = document.get("items") or []
                for item in [document, *items]:
                    if isinstance(item, dict) and item.get("kind") == "Secret":
                        yield "contains a Kubernetes Secret, which belongs in a *.sops.yaml file"
        return

    if not documents:
        yield "is empty"
    for document in documents:
        if not isinstance(document, dict):
            yield "is not encrypted: the top level must be a mapping"
            continue
        metadata = document.pop("sops", None)
        if not (isinstance(metadata, dict) and metadata.get("mac") and metadata.get("age")):
            yield "is not encrypted: it has no SOPS metadata for an age key"
            continue
        if is_manifest(document):
            document = {k: v for k, v in document.items() if k in SECRET_FIELDS}
        for path in plain_values(document, ""):
            yield f"has a value that is not encrypted: {path}"


def main(filenames):
    problems = [f"{name}: {problem}" for name in filenames for problem in check(name)]
    print("\n".join(problems), file=sys.stderr, end="\n" if problems else "")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
