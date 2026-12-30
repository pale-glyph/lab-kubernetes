# Local validation and CI

CI is intentionally credential-free: GitHub-hosted runners have only
`contents: read`, no secrets, SSH, kubeconfig, cloud/OIDC permissions, or live
cluster access. Pull requests use the ordinary `pull_request` event and run
only pinned validators against the checked-out files. CI success is not a
Flux reconciliation or a deployment.

The workflow pins Python, yamllint, PyYAML, Kustomize, kubeconform, Flux, and
Gitleaks versions. Flux CR schemas come from a pinned CRDs-catalog commit.
Kubeconform does not ignore missing schemas, so an unavailable or missing
schema fails validation rather than silently skipping a custom resource.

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
flux install --export | kubeconform -strict -summary -schema-location default
gitleaks dir --redact --exit-code 1 --no-banner .
```

These checks lint YAML, reject plaintext Kubernetes Secrets, render each
Kustomize tree, validate Kubernetes and Flux custom-resource schemas, generate
and validate (but do not save or apply) the pinned Flux install manifest, and
scan repository content with redacted findings. Resolve all failures before
requesting review. PR review remains required for changes to desired state.
