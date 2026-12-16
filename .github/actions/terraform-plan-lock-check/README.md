# terraform-plan-lock-check

Read the repo-wide Terraform plan lock without taking it. Reports `free`, `self` (this PR holds it) or `other` (another PR holds it). A missing lock object is `free`; any other read failure, AccessDenied included, fails the step and is never treated as free. Also returns the decision a plan job acts on: `may-plan`, and a ready-made `message` for the PR when it can't.

Part of the plan lock: a repo-wide "one Terraform-changing PR plans at a time"
claim stored as one S3 object, `<state-key>.planlock`, next to the Terraform
state and separate from Terraform's own `.tflock`. The other operations are
[terraform-plan-lock-acquire](../terraform-plan-lock-acquire/README.md),
[terraform-plan-lock-check](../terraform-plan-lock-check/README.md) and
[terraform-plan-lock-release](../terraform-plan-lock-release/README.md); each is
released and pinned on its own.

Use it where a job must only *observe* the lock (for example a PR's plan job that must not claim it).

Branch on `may-plan`, not on `status`. When `may-plan` is `false`, post
`message` to the PR and fail the job. The message covers both cases:

- No PR holds the lock: "**No plan yet.** Comment `/plan` to take the plan
  lock and plan this PR."
- Another PR holds it: names the holder and its actor, and says to comment
  `/plan` once the holder is applied, or `/unlock` if the holder is abandoned.

The message assumes the caller implements the `/plan` and `/unlock` PR
commands with
[terraform-plan-lock-acquire](../terraform-plan-lock-acquire/README.md) and a
forced
[terraform-plan-lock-release](../terraform-plan-lock-release/README.md).

A missing lock object is `free`. Any other read failure, `AccessDenied`
included, fails the step: it is never treated as "free", or a missing
permission would let every PR plan.

## Getting started

```yaml
steps:
  - uses: aws-actions/configure-aws-credentials@v6
    with:
      role-to-assume: arn:aws:iam::123456789012:role/terraform-plan
      aws-region: us-east-1

  - id: lock
    uses: NerdIT-Tech/.github/.github/actions/terraform-plan-lock-check@terraform-plan-lock-check/v1
    with:
      pr-number: ${{ github.event.pull_request.number }}
      state-bucket: my-terraform-state
      aws-region: us-east-1

  - if: steps.lock.outputs.may-plan == 'false'
    uses: marocchino/sticky-pull-request-comment@v3
    with:
      message: ${{ steps.lock.outputs.message }}

  - if: steps.lock.outputs.may-plan == 'false'
    run: exit 1

  - if: steps.lock.outputs.may-plan == 'true'
    run: terraform plan
```

AWS credentials must already be configured in the job. The role needs
`s3:GetObject`, `s3:PutObject` and `s3:DeleteObject` on the `.planlock` key,
and `s3:ListBucket` on the bucket: without it S3 answers a read of a missing
key with 403 instead of 404, which is treated as an error.

The runner needs `jq` and an AWS CLI v2 recent enough to support conditional
writes and deletes (`--if-none-match`, `--if-match`). GitHub-hosted Ubuntu
runners have both.

## Inputs

| Name | Required | Default | Description |
| ---- | -------- | ------- | ----------- |
| `pr-number` | Yes | -- | Pull request number to compare against the holder. |
| `state-bucket` | Yes | -- | S3 bucket holding the Terraform state object. |
| `aws-region` | Yes | -- | AWS region of the state bucket. |
| `state-key` | No | `terraform.tfstate` | Key of the state object within the bucket (the lock object is this key plus `.planlock`). |

## Outputs

| Name | Description |
| ---- | ----------- |
| `status` | `free`, `self` (this PR holds it) or `other` (another PR holds it). |
| `holder` | PR number holding the lock after the operation; empty when free or released. |
| `holder-actor` | Login recorded for the holder; empty when free or released. |
| `may-plan` | `true` when this PR holds the lock and may plan, otherwise `false`. Branch on this, not on `status`. |
| `message` | When `may-plan` is `false`, a one-line Markdown PR comment that says why and how to get a plan (`/plan`, or `/unlock` for an abandoned holder). Empty when `may-plan` is `true`. |

Inputs are validated before they reach S3 or any PR comment: `pr-number` must
be digits and `actor` a GitHub login.
The actor read back from the lock object is checked the same way. If it
isn't a GitHub login, `holder-actor` is empty and any `message` omits it.
