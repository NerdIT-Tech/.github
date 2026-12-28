# Changelog

## [2.0.0](https://github.com/NerdIT-Tech/.github/compare/terraform-init-s3/v1.0.2...terraform-init-s3/v2.0.0) (2026-12-28)


### ⚠ BREAKING CHANGES

* **terraform:** The terraform-version input is now tofu-version, and terraform-plan needs tofu on the PATH.

### Features

* **terraform:** run OpenTofu in the terraform actions ([#185](https://github.com/NerdIT-Tech/.github/issues/185)) ([2105c34](https://github.com/NerdIT-Tech/.github/commit/2105c347f9bd89320ec5eca41287bd2614b2af0d))

## [1.0.2](https://github.com/NerdIT-Tech/.github/compare/terraform-init-s3/v1.0.1...terraform-init-s3/v1.0.2) (2026-09-04)


### Bug Fixes

* **ci:** [#34](https://github.com/NerdIT-Tech/.github/issues/34) relative action references resolve against caller repo, not this one ([#35](https://github.com/NerdIT-Tech/.github/issues/35)) ([a6dfc7a](https://github.com/NerdIT-Tech/.github/commit/a6dfc7ae264b00ba0d2f09105c78495ce54a5050))

## [1.0.1](https://github.com/NerdIT-Tech/.github/compare/terraform-init-s3/v1.0.0...terraform-init-s3/v1.0.1) (2026-08-15)


### Bug Fixes

* **actions:** fully-qualify sibling composite action refs ([#37](https://github.com/NerdIT-Tech/.github/issues/37)) ([8d6c65a](https://github.com/NerdIT-Tech/.github/commit/8d6c65a37b32376ae8e8930433b1eefb74ad1878)), closes [#36](https://github.com/NerdIT-Tech/.github/issues/36)

## 1.0.0 (2026-08-06)


### Features

* add terraform-init-s3 composite action ([#6](https://github.com/NerdIT-Tech/.github/issues/6)) ([f7726dd](https://github.com/NerdIT-Tech/.github/commit/f7726dd5cbcaff380e6185736b5614c7dff704bf))
