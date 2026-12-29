# .github

Default community files for the NerdIT-Tech organization. GitHub uses a file from this repository in every NerdIT-Tech repository that doesn't have its own copy.

| File | Where it appears |
|---|---|
| [CONTRIBUTING.md](CONTRIBUTING.md) | Repositories without their own contributing guide |
| [SECURITY.md](SECURITY.md) | Repositories without their own security policy |
| [profile/README.md](profile/README.md) | The [organization's page](https://github.com/NerdIT-Tech) |

## Looking for the shared actions and workflows?

They moved to [NerdIT-Tech/actions](https://github.com/NerdIT-Tech/actions). To update a caller, change the repository name and keep the path and tag:

```diff
- uses: NerdIT-Tech/.github/.github/actions/terraform-plan@terraform-plan/v2
+ uses: NerdIT-Tech/actions/.github/actions/terraform-plan@terraform-plan/v2
```

The old tags stay in this repository so that existing callers keep working, but new versions are released only in `NerdIT-Tech/actions`.
