# Bootstrap, encrypted files, and recovery

## Prerequisites and human-operated bootstrap

Bootstrap is deliberately not part of CI. Before any live bootstrap, an
authorized operator must confirm that K3s is the approved target, the API is
reachable only through the approved private access path, Kubernetes Secret
encryption at rest is enabled, and the K3s-to-AWS issuer and controller-level
Flux workload identity are approved and tested. The linked
[identity design](https://github.com/pale-glyph/lab-ansible/blob/main/docs/sops-and-k3s-aws-identity.md)
is explicitly design-only: it does not approve changing the issuer or
enabling federation. Stop if those prerequisites or a recovery plan are
missing.

Use the pinned Flux CLI version from [validation](VALIDATION.md) in a trusted
operator environment that can privately reach the API. Install Flux v2.6.4.
Review the rendered install output locally and apply it through the private
API. Do not use `flux bootstrap github`: this public repository is read through
unauthenticated HTTPS and requires no persistent GitHub write token. Seed the
source and root sync only after the KMS key, narrow role trust, and projected
token configuration are approved:

```sh
set -eu
set +x
: "${FLUX_SOPS_ROLE_ARN:?set the approved role ARN in the operator environment}"
flux install --version=2.6.4 --export > /tmp/flux-install.yaml
kubectl apply -f /tmp/flux-install.yaml
kubectl patch clusterrole crd-controller --type=json \
  -p='[
    {"op":"test","path":"/rules/10/resources/0","value":"serviceaccounts/token"},
    {"op":"remove","path":"/rules/10"}
  ]'
kubectl set env deployment/kustomize-controller -n flux-system \
  AWS_REGION=eu-west-2 \
  AWS_ROLE_ARN="$FLUX_SOPS_ROLE_ARN" \
  AWS_WEB_IDENTITY_TOKEN_FILE=/var/run/secrets/aws-iam/token
kubectl patch deployment/kustomize-controller -n flux-system --type=strategic --patch '
spec:
  template:
    spec:
      volumes:
        - name: aws-iam-token
          projected:
            sources:
              - serviceAccountToken:
                  audience: sts.amazonaws.com
                  expirationSeconds: 3600
                  path: token
      containers:
        - name: manager
          volumeMounts:
            - name: aws-iam-token
              mountPath: /var/run/secrets/aws-iam
              readOnly: true
'
kubectl rollout status deployment/kustomize-controller -n flux-system
kubectl apply -k clusters/lab/flux-system
```

The export is a reviewable preview, not a committed bootstrap artifact. Keep
kubeconfigs and temporary install output outside Git. Verify the source is
`https://github.com/pale-glyph/lab-kubernetes` and uses the public `main`
branch. A successful CI run proves neither private API reachability nor live
reconciliation. The projected token and AWS SDK settings are an explicit
human-operated setup step; verify token rotation and STS refresh before
enabling SOPS. Repeat the reviewed patch after Flux installation upgrades if
the deployment is regenerated. Flux v2.6.4's default `crd-controller`
ClusterRole grants Flux controllers cluster-wide TokenRequest access; the
pinned manifest's `/rules/10` rule is removed because controller-level
workload identity does not need it. The patch tests that exact rule first and
fails closed if the pinned rule layout changes. Verify it remains absent after
upgrades.

The root sync and all workload changes are pull-based. The workload Flux
Kustomization remains `suspend: true` in Git until its dedicated SOPS identity
and encrypted fixture are ready. Set `FLUX_SOPS_ROLE_ARN` only in the trusted
operator's local environment to the approved role. Confirm the role trusts
only the verified issuer, the `sts.amazonaws.com` audience, and
`system:serviceaccount:flux-system:kustomize-controller`. Its permissions
must allow only `kms:Decrypt` on the dedicated SOPS KMS key; no static AWS
keys or node-wide credentials are acceptable.

## SOPS and harmless reconciliation test

The Terraform KMS root defines the dedicated `alias/lab/sops` key. After that
key exists and the operator identity is authorized, retrieve its exact ARN
using the procedure in
[lab-terraform KMS guidance](https://github.com/pale-glyph/lab-terraform/blob/main/kms/README.md).
Update `.sops.yaml` to use that ARN before encrypting. The creation rule is
limited to `applications/workloads/flux-sops-test/*.sops.yaml` and encrypts
only Secret `data`/`stringData` values. Keep SOPS structure and key names
non-sensitive.

From the repository root, create a dummy-only Secret in a mode-700 temporary
directory, encrypt it directly to the tracked SOPS path with the configured
rule, and never write plaintext under the repository:

```sh
set +x
workdir="$(mktemp -d)"
chmod 700 "$workdir"
trap 'rm -rf "$workdir"' EXIT
cat > "$workdir/demo-secret.yaml" <<'YAML'
apiVersion: v1
kind: Secret
metadata:
  name: demo-secret
type: Opaque
stringData:
  value: dummy-only-change-me
YAML
sops --encrypt --input-type yaml --output-type yaml \
  "$workdir/demo-secret.yaml" \
  > applications/workloads/flux-sops-test/demo-secret.sops.yaml
```

Add the encrypted file to that workload directory's `kustomization.yaml`.
Review only its encrypted form; do not use `sops --decrypt`, `kubectl get
secret -o yaml`, shell tracing, or commands that print decrypted content in
CI, tickets, or logs. Commit only the ciphertext and dummy values. Once a
reviewed PR includes the encrypted fixture and the controller workload
identity, set the workload Kustomization's `suspend` to `false` in Git. Check
Secret existence without its payload, for example with
`kubectl get secret demo-secret -n flux-sops-test -o name`, and confirm
namespace, Deployment, and Flux Ready status without printing Secret data.

For the failure/recovery exercise, make a controlled test commit that damages
only one ciphertext value in the dummy fixture. Confirm the workload
Kustomization reports decryption failure and does not apply the invalid
revision, using status and events rather than plaintext-bearing output.
Revert that test commit or restore a valid ciphertext generated with the
approved SOPS KMS ARN, then confirm Ready and the harmless Deployment
reconciles. Do not disable or alter the real KMS key or live role policy to
simulate failure.

Changing an environment-backed Secret does not update an existing process
environment. After a successful encrypted update, restart the demonstration
Deployment and wait for rollout:

```sh
kubectl rollout restart deployment/secret-consumer -n flux-sops-test
kubectl rollout status deployment/secret-consumer -n flux-sops-test
```

The test container does not print or otherwise expose its dummy value.

## At-rest protection, RBAC, and teardown

Before reconciling any Secret, verify the host's K3s Secret encryption status
with the approved operator procedure (for K3s, run
`sudo k3s secrets-encryption status`). If encryption is disabled, stop and
have the host owner enable and verify it through `lab-ansible` before
continuing. Do not treat base64 output from the Kubernetes API as proof of
encryption at rest. The test Pod disables service-account token automount;
only the `kustomize-controller` pod receives the projected AWS identity
token. Application Pods do not need AWS access.

For teardown, first suspend workload reconciliation in a reviewed Git change.
Remove the demonstration Deployment and encrypted Secret from Git, reconcile,
and verify they are gone. The namespace Kustomization has prune disabled; only
after confirming the namespace contains no unrelated resources may an
authorized operator delete `flux-sops-test`. Remove the source/root sync only
after dependent reconciliation is stopped. Flux uninstall, KMS key deletion,
issuer changes, and host changes are separate reviewed operations; never
remove the KMS key while ciphertext or backups still depend on it.

## Recovery boundaries

To recover from an invalid ciphertext or decryption failure, restore a known
good encrypted commit or repair it locally with the authorized KMS identity,
then verify Flux Ready without logging plaintext. If KMS access is lost, have
an administrator restore narrowly scoped access; do not put credentials in
Git or CI. If the key is unavailable or compromised, preserve existing
ciphertext and follow the key owner's backup, rotation, and re-encryption
procedure.

Flux restores declared Kubernetes resources from Git; it does not recover
etcd/cluster state, persistent-volume data, cloud infrastructure, host
configuration, issuer material, or encryption keys. Recovery of those systems
belongs to their documented owners (`lab-terraform`, `lab-ansible`, and the
cluster operator). Do not force-push desired-state history or treat CI
success as evidence that recovery succeeded.
