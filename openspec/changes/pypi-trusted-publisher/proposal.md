## Why

PyPI 提醒本项目已配置 Trusted Publisher，但发布工作流仍用 `PYPI_API_TOKEN` 上传。API token 发布已被标记为弃用方向，PyPI 建议只走 Trusted Publisher。

## What Changes

发布步骤删除 `user` 与 `password`，改由 `pypa/gh-action-pypi-publish@release/v1` 默认的 OIDC 流程认证。`deploy` 作业声明 `permissions: contents: read` 与 `id-token: write`。顺带把 `actions/checkout` 与 `actions/setup-python` 从 `@v2` 升到 `@v4`。触发条件不变。

## Impact

包内容和接口不变，本次无需发版。合并后 `PYPI_API_TOKEN` Secret 即失效，待确认发布成功后删除；pypi.org 侧 token `get_holiday_cn_actions` 需用户手动删除。验证方式：合并后下一次发版的发布运行不读 Secret、以 OIDC 完成。
