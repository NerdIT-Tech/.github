# Changelog

## [2.0.0](https://github.com/NerdIT-Tech/.github/compare/terraform-lint-scan/v1.0.2...terraform-lint-scan/v2.0.0) (2026-12-28)


### ⚠ BREAKING CHANGES

* **terraform:** The terraform-version input is now tofu-version, and terraform-plan needs tofu on the PATH.

### Features

* **terraform:** run OpenTofu in the terraform actions ([#185](https://github.com/NerdIT-Tech/.github/issues/185)) ([2105c34](https://github.com/NerdIT-Tech/.github/commit/2105c347f9bd89320ec5eca41287bd2614b2af0d))

## [1.0.2](https://github.com/NerdIT-Tech/.github/compare/terraform-lint-scan/v1.0.1...terraform-lint-scan/v1.0.2) (2026-09-04)


### Bug Fixes

* **terraform-lint-scan:** document why sibling actions use full paths ([#41](https://github.com/NerdIT-Tech/.github/issues/41)) ([19df023](https://github.com/NerdIT-Tech/.github/commit/19df023a0bca4d97039a26568383f25d4a34e4ea))

## [1.0.1](https://github.com/NerdIT-Tech/.github/compare/terraform-lint-scan/v1.0.0...terraform-lint-scan/v1.0.1) (2026-08-15)


### Bug Fixes

* **actions:** fully-qualify sibling composite action refs ([#37](https://github.com/NerdIT-Tech/.github/issues/37)) ([8d6c65a](https://github.com/NerdIT-Tech/.github/commit/8d6c65a37b32376ae8e8930433b1eefb74ad1878)), closes [#36](https://github.com/NerdIT-Tech/.github/issues/36)

## 1.0.0 (2026-08-06)


### Features

* add terraform-lint-scan composite action ([#7](https://github.com/NerdIT-Tech/.github/issues/7)) ([5df2ead](https://github.com/NerdIT-Tech/.github/commit/5df2ead3b2dcd0a78d38eb68825b23af165527b7))
* post inline GitHub annotations from terraform lint/scan actions ([#16](https://github.com/NerdIT-Tech/.github/issues/16)) ([7141dfc](https://github.com/NerdIT-Tech/.github/commit/7141dfc00264c65a4e1c264e802408491b47a645))
