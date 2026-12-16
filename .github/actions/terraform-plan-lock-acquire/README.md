# terraform-plan-lock-acquire

Take the repo-wide Terraform plan lock for a pull request: one S3 object (`<state-key>.planlock`) next to the state, written with an S3 conditional write (If-None-Match) so two PRs racing for it cannot both win. Reports `acquired`, `self` (this PR already held it) or `other` (another PR holds it, left untouched), plus an `acquired` decision and a ready-made refusal `message`.

Part of the plan lock: a repo-wide "one Terraform-changing PR plans at a time"
claim stored as one S3 object, `<state-key>.planlock`, next to the Terraform
state and separate from Terraform's own `.tflock`. The other operations are
[terraform-plan-lock-acquire](../terraform-plan-lock-acquire/README.md),
[terraform-plan-lock-check](../terraform-plan-lock-check/README.md) and
[terraform-plan-lock-release](../terraform-plan-lock-release/README.md); each is
released and pinned on its own.

The lock holds `{"pr": 7, "actor": "alice", "acquired_at": "..."}`. A PR that loses a race for it re-reads the lock and reports the winner as `other`.

Branch on the `acquired` output, not on `status`: `true` means this PR holds
the lock now, whether it just took it or already held it. When `acquired` is
`false`, reply to the `/plan` comment with `message`. It names the holder and
its actor, and says to comment `/plan` once the holder is applied, or
`/unlock` if the holder is abandoned. Read `status` only to tell a new lock
(`acquired`) from one this PR already held (`self`).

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
    uses: NerdIT-Tech/.github/.github/actions/terraform-plan-lock-acquire@terraform-plan-lock-acquire/v1
    with:
      pr-number: ${{ github.event.pull_request.number }}
      actor: ${{ github.actor }}
      state-bucket: my-terraform-state
      aws-region: us-east-1

  - if: steps.lock.outputs.acquired == 'false'
    env:
      GH_TOKEN: ${{ github.token }}
      MESSAGE: ${{ steps.lock.outputs.message }}
      PR: ${{ github.event.pull_request.number }}
    run: gh pr comment "${PR}" --body "${MESSAGE}"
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
| `pr-number` | Yes | -- | Pull request number taking the lock. |
| `actor` | Yes | -- | GitHub login recorded in the lock and shown to blocked PRs. |
| `state-bucket` | Yes | -- | S3 bucket holding the Terraform state object. |
| `aws-region` | Yes | -- | AWS region of the state bucket. |
| `state-key` | No | `terraform.tfstate` | Key of the state object within the bucket (the lock object is this key plus `.planlock`). |

## Outputs

| Name | Description |
| ---- | ----------- |
| `status` | `acquired` (newly taken), `self` (this PR already held it) or `other` (another PR holds it). |
| `holder` | PR number holding the lock after the operation; empty when free or released. |
| `holder-actor` | Login recorded for the holder; empty when free or released. |
| `acquired` | `true` when this PR holds the lock after the call (`acquired` or `self`), `false` when another PR holds it. Branch on this, not on `status`. |
| `message` | When `acquired` is `false`, a one-line Markdown reply to the `/plan` comment that names the holder and says what to do next. Empty when `acquired` is `true`. |

Inputs are validated before they reach S3 or any PR comment: `pr-number` must
be digits and `actor` a GitHub login.
The actor read back from the lock object is checked the same way. If it
isn't a GitHub login, `holder-actor` is empty and any `message` omits it.
