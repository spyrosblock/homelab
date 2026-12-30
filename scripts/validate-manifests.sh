#!/usr/bin/env bash
# Render every Kustomize folder and validate the result with kubeconform.
set -euo pipefail

cd "$(dirname "$0")/.."

roots=()
for dir in clusters infrastructure apps; do
  if [[ -d "$dir" ]]; then roots+=("$dir"); fi
done
if [[ ${#roots[@]} -eq 0 ]]; then
  echo "No manifests yet"
  exit 0
fi

# Secrets are skipped because the `sops` field is not part of their schema.
validate() {
  kubeconform -strict -summary -skip Secret \
    -schema-location default \
    -schema-location 'https://raw.githubusercontent.com/datreeio/CRDs-catalog/main/{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json' \
    "$@"
}

failed=0

# Flux applies the files in clusters/ directly, without a kustomization.yaml.
if [[ -d clusters ]]; then
  echo "==> clusters (plain files)"
  validate -ignore-filename-pattern '(^|/)kustomization\.ya?ml$' clusters || failed=1
fi

while IFS= read -r -d '' file; do
  # Components are only valid as part of the Kustomization that includes them.
  if grep -q '^kind: Component$' "$file"; then continue; fi
  dir="$(dirname "$file")"
  echo "==> $dir"
  # Not a plain pipe: a failed render must not look like valid empty output.
  if rendered="$(kubectl kustomize "$dir")"; then
    validate - <<<"$rendered" || failed=1
  else
    failed=1
  fi
done < <(find "${roots[@]}" \( -name kustomization.yaml -o -name kustomization.yml \) -print0 | sort -z)

exit "$failed"
