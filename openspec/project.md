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

## 发布

规范工具只供开发使用。合并请求不发布包，发布由标签触发。
