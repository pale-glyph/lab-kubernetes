# Repository guidance

- Keep AWS infrastructure in `lab-terraform` and host provisioning in
  `lab-ansible`; do not add live-cluster automation here.
- Keep Flux reconciliation pull-based. Order controller installation, shared
  configuration, and applications with Flux `dependsOn` relationships.
- Do not commit credentials, plaintext Kubernetes Secrets, kubeconfigs, or
  cluster state. Encrypted SOPS resources may be committed; see
  [operations guidance](docs/OPERATIONS.md).
- Keep CI credential-free and read-only. Do not add SSH, cloud credentials,
  OIDC permissions, cluster access, or privileged execution of pull-request
  code.
- Follow the validation steps in [the guide](docs/VALIDATION.md) before
  proposing changes.
