# lab-gitops

Public, pull-based GitOps configuration for the single-node K3s lab. AWS
infrastructure and host provisioning remain in
[lab-terraform](https://github.com/pale-glyph/lab-terraform) and
[lab-ansible](https://github.com/pale-glyph/lab-ansible), respectively. This
repository does not deploy production workloads or bootstrap a cluster.

- [Repository structure and reconciliation order](docs/GITOPS.md)
- [Local validation and CI](docs/VALIDATION.md)
- [Bootstrap and recovery boundaries](docs/OPERATIONS.md)
