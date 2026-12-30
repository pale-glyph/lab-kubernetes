#!/usr/bin/env python3
"""Reject Kubernetes Secret documents unless their payload is SOPS-encrypted."""

from pathlib import Path
import sys

import yaml


def is_sops_encrypted_secret(document):
    if not isinstance(document, dict) or document.get("kind") != "Secret":
        return True

    if not isinstance(document.get("sops"), dict):
        return False

    payloads = []
    for field in ("data", "stringData"):
        values = document.get(field)
        if isinstance(values, dict):
            payloads.extend(values.values())

    return bool(payloads) and all(
        isinstance(value, str) and value.startswith("ENC[") for value in payloads
    )


def main():
    failed = False
    for path in sorted(Path(".").rglob("*")):
        if not path.is_file() or path.suffix not in (".yaml", ".yml"):
            continue
        if ".git" in path.parts:
            continue

        try:
            documents = yaml.safe_load_all(path.read_text(encoding="utf-8"))
            if any(not is_sops_encrypted_secret(document) for document in documents):
                print(f"{path}: plaintext or unencrypted Kubernetes Secret is not allowed")
                failed = True
        except (OSError, yaml.YAMLError) as error:
            print(f"{path}: could not inspect YAML ({type(error).__name__})")
            failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
