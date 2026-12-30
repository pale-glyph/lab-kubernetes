import subprocess
import sys
import unittest

import yaml


SCRIPT = ".github/scripts/check-kubernetes-secrets.py"


class SopsSchemaNormalizationTests(unittest.TestCase):
    def normalize(self, source):
        return subprocess.run(
            [sys.executable, SCRIPT, "--schema-safe"],
            input=source,
            capture_output=True,
            check=False,
            text=True,
        )

    def test_encrypted_secret_is_sanitized_for_schema_validation(self):
        result = self.normalize(
            """\
apiVersion: v1
kind: Secret
metadata:
  name: demo
data:
  token: ENC[AES256_GCM,data:dummy,iv:dummy,tag:dummy,type:str]
stringData:
  value: ENC[AES256_GCM,data:dummy,iv:dummy,tag:dummy,type:str]
sops:
  version: 3.9.0
"""
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        document = yaml.safe_load(result.stdout)
        self.assertNotIn("sops", document)
        self.assertEqual(document["data"], {"token": "ZHVtbXk="})
        self.assertEqual(document["stringData"], {"value": "dummy"})
        self.assertNotIn("ENC[", result.stdout)

    def test_plaintext_secret_is_rejected_without_echoing_values(self):
        result = self.normalize(
            """\
apiVersion: v1
kind: Secret
metadata:
  name: demo
stringData:
  value: do-not-print
"""
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("do-not-print", result.stdout + result.stderr)

    def test_non_secret_document_passes_through(self):
        source = "apiVersion: v1\nkind: ConfigMap\nmetadata:\n  name: demo\n"
        result = self.normalize(source)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(yaml.safe_load(result.stdout)["kind"], "ConfigMap")


if __name__ == "__main__":
    unittest.main()
