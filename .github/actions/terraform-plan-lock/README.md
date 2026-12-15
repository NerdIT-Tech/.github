# terraform-plan-lock

A repo-wide "one Terraform-changing PR plans at a time" lock, stored as one S3
object, `<state-key>.planlock`, next to the Terraform state. It is separate
from Terraform's own `.tflock`, so neither can clobber the other.

- `acquire` takes the lock with an S3 conditional write (`If-None-Match: *`),
  so two PRs racing for it cannot both win. If another PR holds it, nothing
  changes and the holder is reported.
- `check` only reads the lock.
- `release` deletes it with `If-Match` on the ETag it just read. If the lock
  changed hands in between (released, then taken by another PR), the delete
  is rejected, the lock is re-read, and the other PR's lock is left alone.

A missing lock object is `free`. Any other read failure, `AccessDenied`
included, fails the step: it is never treated as "free", or a missing
permission would let every PR plan.

The lock holds `{"pr": 7, "actor": "alice", "acquired_at": "..."}`. There is
no TTL: it is released by the holder's apply, by closing the holder PR, or by
a forced release. To free a wedged lock by hand, delete the object.

## Getting started

```yaml
steps:
  - uses: aws-actions/configure-aws-credentials@v6
    with:
      role-to-assume: arn:aws:iam::123456789012:role/terraform-plan
      aws-region: us-east-1

  - id: lock
    uses: NerdIT-Tech/.github/.github/actions/terraform-plan-lock@terraform-plan-lock/v1
    with:
      op: acquire
      pr-number: ${{ github.event.pull_request.number }}
      actor: ${{ github.actor }}
      state-bucket: my-terraform-state
      aws-region: us-east-1

  - if: steps.lock.outputs.status == 'other'
    run: echo "locked by #${{ steps.lock.outputs.holder }}"
```

AWS credentials must already be configured in the job. The role needs
`s3:GetObject`, `s3:PutObject` and `s3:DeleteObject` on the `.planlock` key,
and `s3:ListBucket` on the bucket: without it S3 answers a read of a missing
key with 403 instead of 404, which this action correctly treats as an error.

The runner needs `jq` and an AWS CLI v2 recent enough to support conditional
writes and deletes (`--if-none-match`, `--if-match`). GitHub-hosted Ubuntu
runners have both.

## Inputs

| Name           | Required | Default             | Description |
| -------------- | -------- | ------------------- | ----------- |
| `op`           | Yes      | --                  | `acquire`, `check` or `release`. |
| `state-bucket` | Yes      | --                  | S3 bucket holding the Terraform state object. |
| `aws-region`   | Yes      | --                  | AWS region of the state bucket. |
| `state-key`    | No       | `terraform.tfstate` | Key of the state object. The lock object is this key plus `.planlock`. |
| `pr-number`    | No       | `""`                | Pull request number. Required for `acquire` and `check`. For `release` it names the holder allowed to release; it may be empty only with `force`. |
| `actor`        | No       | `""`                | GitHub login recorded in the lock. Required for `acquire`. |
| `force`        | No       | `"false"`           | `true` makes `release` delete the lock whoever holds it. |

## Outputs

| Name           | Description |
| -------------- | ----------- |
| `status`       | `acquire`: `acquired`, `self` (this PR already held it) or `other`. `check`: `free`, `self` or `other`. `release`: `released`, `free` (nothing held) or `other` (held by another PR, left in place). |
| `holder`       | PR number holding the lock after the operation; empty when free or released. |
| `holder-actor` | Login recorded for the holder; empty when free or released. |

`pr-number` and `actor` are validated (digits only; a GitHub login) before
they reach S3 or any PR comment. A malformed value fails the step.
