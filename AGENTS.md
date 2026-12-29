# AGENTS.md

The NerdIT-Tech organization's default community files and public profile. A merge to `main` changes what other repositories show, so write for readers who have never seen this one.

## What each file reaches

- `CONTRIBUTING.md` and `SECURITY.md`: every repository in the organization without its own copy. Keep them free of rules that hold in only some repositories.
- `profile/README.md`: the organization's public page. List only projects that an outside developer might use.
- `README.md`, `AGENTS.md`, and `.github/workflows/`: this repository only.

In the inherited files, link with full URLs. A relative link breaks when another repository shows the file.

## Rules that differ from defaults

- Shared actions and workflows belong in [NerdIT-Tech/actions](https://github.com/NerdIT-Tech/actions).
- Keep every existing tag. Callers that haven't moved to `NerdIT-Tech/actions` still run from them.
- Pull request titles need a scope and an issue number: `docs(security): #12 shorten the policy`.

## Writing standard

Write all output, including replies, commits, pull requests, and docs, in the [Google developer documentation style](https://developers.google.com/style).
