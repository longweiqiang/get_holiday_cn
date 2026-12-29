## ADDED Requirements

### Requirement: 发布使用可信发布者

#### Scenario: 推送发布标签

- **WHEN** 发布工作流被标签触发
- **THEN** 以 GitHub Actions OIDC 令牌向 PyPI 认证，不读取任何 API token Secret；作业仅授予 `contents: read` 与 `id-token: write`。

#### Scenario: 发布失败或弃用凭据

- **WHEN** PyPI 拒绝发布或提示仍存在 API token
- **THEN** 取运行日志定位原因并报告，不再回退到 token 发布。
