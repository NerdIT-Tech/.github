# terraform-plan-lock-release

Release the repo-wide Terraform plan lock. Deletes it with an If-Match on the ETag it just read, so a release can never delete a lock that changed hands in between. Releases only when the PR is the holder, unless `force` is true. Reports `released`, `free` (nothing was held) or `other` (held by another PR, left in place).

Part of the plan lock: a repo-wide "one Terraform-changing PR plans at a time"
claim stored as one S3 object, `<state-key>.planlock`, next to the Terraform
state and separate from Terraform's own `.tflock`. The other operations are
[terraform-plan-lock-acquire](../terraform-plan-lock-acquire/README.md),
[terraform-plan-lock-check](../terraform-plan-lock-check/README.md) and
[terraform-plan-lock-release](../terraform-plan-lock-release/README.md); each is
released and pinned on its own.

There is no TTL: the lock is released by the holder's apply, by closing the holder PR, or by a forced release. To free a wedged lock by hand, delete the `.planlock` object.

The action doesn't decide *when* to release. That depends on events only the
caller sees, such as whether an apply succeeded or a PR merged. The two inputs
cover every release rule: the holder's own release passes `pr-number`, and an
override such as a `/unlock` command passes `force: true`.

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
    uses: NerdIT-Tech/.github/.github/actions/terraform-plan-lock-release@terraform-plan-lock-release/v1
    with:
      pr-number: ${{ github.event.pull_request.number }}
      state-bucket: my-terraform-state
      aws-region: us-east-1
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
| `pr-number` | No | `""` | Pull request number allowed to release. May be empty only with `force`. |
| `force` | No | `"false"` | `true` deletes the lock whoever holds it. Any other value releases only when `pr-number` is the holder. |
| `state-bucket` | Yes | -- | S3 bucket holding the Terraform state object. |
| `aws-region` | Yes | -- | AWS region of the state bucket. |
| `state-key` | No | `terraform.tfstate` | Key of the state object within the bucket (the lock object is this key plus `.planlock`). |

## Outputs

| Name | Description |
| ---- | ----------- |
| `status` | `released`, `free` (nothing was held) or `other` (held by another PR, left in place). |
| `holder` | PR number holding the lock after the operation; empty when free or released. |
| `holder-actor` | Login recorded for the holder; empty when free or released. |

Inputs are validated before they reach S3 or any PR comment: `pr-number` must
be digits and `actor` a GitHub login.
The actor read back from the lock object is checked the same way. If it
isn't a GitHub login, `holder-actor` is empty.
