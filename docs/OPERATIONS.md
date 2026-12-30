# Bootstrap, encrypted files, and recovery

## Human-operated bootstrap

Bootstrap is deliberately not part of CI. An authorized operator must review
the Flux bootstrap guide, confirm the target cluster and repository access, and
run the version-pinned Flux CLI interactively from a trusted environment. Do
not add bootstrap credentials, deploy keys, tokens, kubeconfigs, or generated
install output here. The repository does not bootstrap or change a live
cluster.

For a local, non-applying preview, use the pinned Flux CLI version documented
in [validation](VALIDATION.md) and run `flux install --export`. This generates
manifests only; do not commit them as a substitute for operator-managed
bootstrap.

## Secret handling

Never commit plaintext Kubernetes `Secret` objects. CI rejects Secret
documents unless every payload is SOPS-encrypted and the document has SOPS
metadata. Store decryption keys outside this repository and provision access
through a separately reviewed operational process. Gitleaks also scans files
with findings redacted from logs. `.gitignore` is a convenience, not a
security boundary.

## Recovery boundaries

Flux reconciliation restores declared Kubernetes resources from Git; it does
not recover etcd/cluster state, persistent-volume data, cloud infrastructure,
host configuration, or encryption keys. Recovery of those systems belongs to
their documented owners (`lab-terraform`, `lab-ansible`, and the cluster
operator). Before recovery, identify the authoritative state and follow the
relevant backup and restore procedures. Do not force-push desired-state
history or treat a successful CI run as evidence that recovery succeeded.
