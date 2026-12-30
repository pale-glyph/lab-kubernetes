# GitOps structure and ownership

The cluster pulls desired state from this repository through Flux. CI only
renders and validates files; it has no credentials, cluster connection, or
ability to reconcile changes. Flux bootstrap and live reconciliation are
human-operated; see [operations](OPERATIONS.md).

## Layout

- `clusters/lab`: cluster-specific entry point and composition.
- `infrastructure/controllers`: Flux-managed infrastructure controllers.
- `infrastructure/configs`: shared configuration that depends on controllers.
- `applications/namespaces`: namespace definitions.
- `applications/workloads`: workloads organized by namespace.

The Kustomize files are intentionally empty scaffolds until reviewed
configuration is added. Do not add Flux source credentials or a generated
bootstrap manifest to this public repository.

## Reconciliation order

Keep the dependency direction explicit in Flux `Kustomization` resources:

1. Install Flux controllers and any required CRDs.
2. Reconcile shared infrastructure configuration only after controllers are
   ready.
3. Reconcile namespaces and then their workloads.

Use Flux `dependsOn` to express each dependency (for example, configuration
depends on controllers, and workloads depend on namespaces). Avoid relying on
directory order, filename order, or one large reconciliation for readiness.
Keep namespace objects in `applications/namespaces` and the namespace's
workloads under `applications/workloads/<namespace>`.

AWS resources and host provisioning are owned by `lab-terraform` and
`lab-ansible`. This repository owns only the declarative Kubernetes state that
Flux pulls.
