# maintenance 能力规范

> 本文件由 `openspec/tools/openspec.py` 依据历次变更的规范增量自动合并生成。
> 请勿直接编辑；需要调整行为时新建 `openspec/changes/<名称>/` 变更并归档。

## Requirements

### Requirement: 及时更新项目问题状态

#### Scenario: 提交针对项目问题的修复

- **WHEN** 创建修复合并请求
- **THEN** 正文必须用 `Fixes #编号` 关联对应问题，并核实平台已识别关联。

#### Scenario: 修复已合并

- **WHEN** 修复进入默认分支
- **THEN** 当轮检查问题是否自动关闭。若仍开放，须当轮手动关闭并附修复说明。无论如何关闭，都要在原问题回帖说明验证条件、结果和合并请求，回读确认状态及回帖。

### Requirement: 核对包版本与发布结果

#### Scenario: 准备变更

- **WHEN** 为变更制定验收项
- **THEN** 记录是否影响发行包及目标版本或无需发布的原因。核对 `setup.py`、远端标签与 PyPI，兼容修复递增补丁号，避免复用已发布版本。

#### Scenario: 发布获批

- **WHEN** 修复、规范和版本号已进入 `master` 且测试通过
- **THEN** 在该提交推送与包版本匹配的 `vX.Y.Z` 标签，核实发布工作流对应的提交和结论，再确认 PyPI 最新版本及发行文件。失败时查阅日志并报告原因，不盲目重试。

### Requirement: 发布使用可信发布者

#### Scenario: 推送发布标签

- **WHEN** 发布工作流被标签触发
- **THEN** 以 GitHub Actions OIDC 令牌向 PyPI 认证，不读取任何 API token Secret；作业仅授予 `contents: read` 与 `id-token: write`。

#### Scenario: 发布失败或弃用凭据

- **WHEN** PyPI 拒绝发布或提示仍存在 API token
- **THEN** 取运行日志定位原因并报告，不再回退到 token 发布。
