#!/usr/bin/env bash
# Print the age private key from Azure Key Vault, for SOPS to use:
#
#   export SOPS_AGE_KEY_CMD="$PWD/scripts/age-key.sh"
#
# The key is never written to disk. Requires `az login`.
set -euo pipefail

vault="${HOMELAB_KEY_VAULT:-$(az keyvault list --resource-group homelab-rg --query '[0].name' --output tsv)}"
if [[ -z "$vault" ]]; then
  echo "No Key Vault found in homelab-rg, check the active subscription with 'az account show'" >&2
  exit 1
fi

az keyvault secret show --vault-name "$vault" --name sops-age-key --query value --output tsv
