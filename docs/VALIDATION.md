# Local validation and CI

CI is intentionally credential-free: GitHub-hosted runners have only
`contents: read`, no secrets, SSH, kubeconfig, cloud/OIDC permissions, or live
cluster access. Pull requests use the ordinary `pull_request` event and run
only pinned validators against the checked-out files. CI success is not a
Flux reconciliation or a deployment.

The workflow pins Python, yamllint, PyYAML, Kustomize, kubeconform, Flux, and
Gitleaks versions. Flux CR schemas come from a pinned CRDs-catalog commit.
Kubeconform does not ignore missing schemas, so an unavailable or missing
schema fails validation rather than silently skipping a custom resource. The
Flux install preview's CRD definitions are excluded from kubeconform (which
has no schema for CRD definitions); its other generated resources are checked.

## Run locally

Install the exact versions declared in
`.github/workflows/validate.yaml`, then run:

```sh
yamllint --strict .
python .github/scripts/check-kubernetes-secrets.py
for file in $(find clusters infrastructure applications -name kustomization.yaml -type f); do
  kustomize build "${file%/*}" |
    kubeconform -strict -summary -schema-location default \
      -schema-location 'https://raw.githubusercontent.com/datreeio/CRDs-catalog/30883252474b5f2f5eba6a187d7bdc40da0678da/{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json'
done
flux install --export > /tmp/flux-install.yaml
python - /tmp/flux-install.yaml <<'PY' |
  kubeconform -strict -summary -schema-location default
import sys
import yaml

with open(sys.argv[1], encoding="utf-8") as source:
    yaml.safe_dump_all(
        (doc for doc in yaml.safe_load_all(source)
         if isinstance(doc, dict) and doc.get("kind") != "CustomResourceDefinition"),
        sys.stdout,
        sort_keys=False,
    )
PY
gitleaks dir --redact --exit-code 1 --no-banner .
```

These checks lint YAML, reject plaintext Kubernetes Secrets, render each
Kustomize tree, validate Kubernetes and Flux custom-resource schemas, generate
and validate (but do not save or apply) the pinned Flux install manifest, and
scan repository content with redacted findings. Resolve all failures before
requesting review. PR review remains required for changes to desired state.
