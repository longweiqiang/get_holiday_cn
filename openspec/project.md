# get_holiday_cn

## 项目概述

Python 客户端按日期查询中国法定节假日和调休安排。调用方通过 `getHoliday().assemble_holiday_data(today=...)` 获取分类、星期和节假日详情。

## 技术栈与核心能力

`holiday-query` 覆盖日期查询、按年缓存和结果组装。`requests` 读取 NateScarlet/holiday-cn 年度数据，标准库处理 JSON 和日期。测试用 `unittest` 模拟网络并隔离缓存。

## 开发流程

1. 在仓库根目录执行 `python3 openspec/tools/openspec.py list`。先读 `specs/` 下的基线和相关待归档变更，缺陷先复现。
2. 在 `openspec/changes/<名称>/` 写 `proposal.md`（原因、方案、影响）、`tasks.md`（验收项）和 `specs/holiday-query/spec.md`（增量）。沿用首个归档的标题格式。新增用 `ADDED`，修改或移除用 `MODIFIED` 或 `REMOVED`，后两种须与基线需求同名。每条新增或修改的需求写明触发条件和预期结果。
3. 执行下列命令检查格式和范围，先用测试重现问题，再实现。逐项勾选任务并记录实测结果，代码和增量一起提交审阅。

```sh
python3 openspec/tools/openspec.py validate
python3 openspec/tools/openspec.py diff <名称>
python3 -m unittest discover -s tests -v
```

4. 实现合并后，从最新 `master` 单独归档。按依赖顺序执行 `python3 openspec/tools/openspec.py archive <名称>`，核对警告、编号和需求变化。归档是基线来源，禁止手改 `openspec/specs/`。提交归档后连续两次运行 `python3 openspec/tools/openspec.py rebuild`，每次 `git status --short` 都应为空。

## 项目问题跟进约定

针对项目问题的修复必须在合并请求正文写 `Fixes #编号`，并确认平台识别关联。合并当轮检查问题是否已自动关闭。仍开放时，当轮手动关闭并附修复说明。两种情况都必须在原问题回帖，列出合并请求、复现条件和验证结论，再回读确认状态和回帖。发布前只说明已合并，发布验证通过后才能确认可安装版本。

## 版本与发布约定

1. 每次变更在 `tasks.md` 记录发行影响、目标版本或无需发布的原因。维护流程增量写入 `specs/maintenance/spec.md`。核对 `setup.py`、远端标签和 PyPI 最新版本，兼容修复递增补丁号，兼容新功能递增次版本，不兼容变更递增主版本。
2. 合并本身不会发布。发布获批后，确认 `master` 包含修复、规范和新版本号，测试通过且目标版本与标签未占用。只在该提交上创建并推送对应的 `vX.Y.Z` 标签。现有工作流匹配所有标签，避免推送无关标签。
3. 用 `gh run list --workflow python-publish.yml` 核对标签、提交和运行结果。成功后检查 PyPI 最新版本和发行文件，记录运行链接及验证结果。失败时用 `gh run view <运行编号> --log-failed` 定位原因并报告，禁止盲目重试或覆盖已有标签。
