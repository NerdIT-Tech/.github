# terraform-validate

Runs `tofu validate` against the current working directory.

On failure, each diagnostic is also posted as a GitHub annotation
(`::error`/`::warning file=,line=,col=::`), so it shows up inline on the
PR's "Files changed" tab -- the same way `yaml-lint` and `actionlint` do in
this repo.

## Getting started

```yaml
steps:
  - uses: actions/checkout@v7

  - uses: NerdIT-Tech/.github/.github/actions/terraform-init@terraform-init/v2
    with:
      tofu-version: "1.13.13"
      no-backend: "true"

  - uses: NerdIT-Tech/.github/.github/actions/terraform-validate@terraform-validate/v2
    with:
      tofu-version: "1.13.13"
```

Precondition: some prior step in this job must have already run
`tofu init` (e.g. [terraform-init](../terraform-init/README.md) with
`no-backend: "true"`) -- validate reads the `.terraform/` directory that
init populates and doesn't create it itself. `actions/checkout` must also
run before this action, since it has to be resolvable on disk before it can
run.

## Inputs

| Name                | Required | Default | Description |
| -------------------- | -------- | ------- | ----------- |
| `tofu-version`      | Yes      | --      | OpenTofu version to install (`opentofu/setup-opentofu`). |
| `working-directory`  | No       | `.`     | Terraform root to validate. |

## Outputs

None.
