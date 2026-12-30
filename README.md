# Homelab

A K3s cluster on my own hardware, described entirely by this repository.

- **Flux CD** manages everything inside the cluster.
- **Ansible** manages everything on the nodes.
- **Tailscale** is the only network between the nodes.

## Workstation setup

Install `az`, `ansible`, `flux`, `sops`, `age`, `helm`, `kubectl`, `kubeconform`, `gitleaks`, and `pre-commit`.
Then enable the Git hooks, once per clone:

```sh
pre-commit install
```

## Secrets

Secrets are encrypted with SOPS and committed as `*.sops.yaml` files.
The public age key is in `.sops.yaml`, and the private key exists only in Azure Key Vault.
SOPS reads it from there when needed, so it is never written to disk:

```sh
az login
export SOPS_AGE_KEY_CMD="$PWD/scripts/age-key.sh"
sops edit path/to/secret.sops.yaml
```

## Checks

The same checks run before each commit and on each pull request.

| Check | What it prevents |
|---|---|
| `gitleaks` | Committing a credential |
| `scripts/check_sops.py` | Unencrypted values in a `*.sops.yaml` file, or a Kubernetes Secret anywhere else |
| `yamllint`, `ansible-lint` | Broken or inconsistent YAML and Ansible code |
| `scripts/validate-manifests.sh` | Invalid Kubernetes manifests, only on pull requests |

Run them by hand with `pre-commit run --all-files` and `scripts/validate-manifests.sh`.
