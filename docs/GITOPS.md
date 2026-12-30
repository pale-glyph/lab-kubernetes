# GitOps structure and ownership

The cluster pulls desired state from this repository through Flux. CI only
renders and validates files; it has no credentials, cluster connection, or
ability to reconcile changes. Flux bootstrap and live reconciliation are
human-operated; see [operations](OPERATIONS.md).

## Layout

- `clusters/lab/flux-system`: read-only HTTPS Git source and root sync seeded
  by an operator after installing Flux.
- `clusters/lab/reconciliation`: ordered Flux `Kustomization` resources.
- `infrastructure/controllers`: Flux-managed infrastructure controllers.
- `infrastructure/configs`: shared configuration that depends on controllers.
- `applications/namespaces`: namespace definitions.
- `applications/workloads`: workloads organized by namespace.

The workload reconciliation is intentionally suspended until the approved
K3s-to-AWS identity, exact SOPS KMS ARN, and encrypted dummy test Secret are
reviewed and present. Do not unsuspend it as a way to bypass these
prerequisites.

## Reconciliation order and safety

Flux reconciles controllers first, shared configuration after controllers,
namespaces after configuration, then workloads after namespaces. Each stage
has an explicit `dependsOn` and waits for readiness; ordering does not depend
on filenames or Kustomize resource order. Controller/configuration and
namespace Kustomizations do not prune. The workload Kustomization has prune
enabled but is restricted to the isolated `flux-sops-test` namespace by
`targetNamespace`; do not add existing resources to that path.

The SOPS decrypting identity is the `kustomize-controller` service account in
`flux-system`, using a projected, short-lived STS-audience token. Only the
workloads Kustomization requests SOPS decryption. Configure the controller's
approved AWS web-identity settings and trust outside this repository's
bootstrap until the exact issuer, role, audience, subject, and KMS policy have
passed the review described in the
[Ansible identity design](https://github.com/pale-glyph/lab-ansible/blob/main/docs/sops-and-k3s-aws-identity.md).
Do not grant node-wide credentials, static AWS credentials, or AWS access to
application pods.

AWS resources and host provisioning are owned by `lab-terraform` and
`lab-ansible`. This repository owns only the declarative Kubernetes state that
Flux pulls.
