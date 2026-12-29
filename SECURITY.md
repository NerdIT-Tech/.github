# Security policy

This policy applies to every NerdIT-Tech repository that doesn't have its own `SECURITY.md` file.

## Report a vulnerability

**Don't open a public issue, discussion, or pull request.** Report the vulnerability privately on GitHub:

1. Go to the affected repository.
1. Open the **Security** tab, and then click **Report a vulnerability**.

Include:

- The affected version, tag, or commit
- The steps to reproduce the problem, or a minimal proof of concept
- What an attacker could do with it

You can expect a first response within 5 business days. After we confirm the problem, we'll agree on a disclosure date with you.

## Supported versions

Only the latest release gets security fixes. If a repository has no releases, only its default branch does.

In [NerdIT-Tech/actions](https://github.com/NerdIT-Tech/actions), each component has its own releases, and only a component's latest release gets fixes. For example, after `terraform-plan/v2.0.0`, the `v1` tags get none.
