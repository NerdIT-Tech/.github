# terraform-fmt

Fails if any `.tf` file isn't canonically formatted. Standalone and
order-independent -- unlike `tofu validate`, `fmt` doesn't need
`tofu init` first.

When `check` is `true` and the check fails, each unformatted hunk is also
posted as a GitHub annotation (`::error file=,line=,title=::`), so it shows
up inline on the PR's "Files changed" tab -- the same way `yaml-lint` and
`actionlint` do in this repo.

## Getting started

```yaml
steps:
  - uses: actions/checkout@v7

  - uses: NerdIT-Tech/.github/.github/actions/terraform-fmt@terraform-fmt/v2
    with:
      tofu-version: "1.13.13"
```

`actions/checkout` must run before this action -- like any local action, it
has to be resolvable on disk before it can run.

## Inputs

| Name                | Required | Default | Description |
| ------------------- | -------- | ------- | ----------- |
| `tofu-version`      | Yes      | --      | OpenTofu version to install (`opentofu/setup-opentofu`). |
| `check`             | No       | `true`  | Fail instead of writing changes back to disk (`-check`). |
| `recursive`         | No       | `true`  | Process subdirectories too (`-recursive`). |
| `diff`              | No       | `true`  | Print a diff of changes needed (`-diff`). |
| `working-directory` | No       | `.`     | Terraform root to check. |

## Outputs

None.
