# holiday-query 能力规范

> 本文件由 `openspec/tools/openspec.py` 依据历次变更的规范增量自动合并生成。
> 请勿直接编辑；需要调整行为时新建 `openspec/changes/<名称>/` 变更并归档。

## Requirements

### Requirement: 按日期查询节假日和调休

客户端默认查询今天，支持指定日期。合并查询年份及前后各一年的记录，未来年份以当前年为中心取三年。

#### Scenario: 命中具名记录

- **WHEN** 日期匹配节假日或调休上班记录
- **THEN** `code` 和 `type.status` 均为 0，休假类型为 2，调休上班类型为 3，`holiday` 包含日期、名称和休假标志。

### Requirement: 按年复用本地缓存

#### Scenario: 年度文件可用

- **WHEN** 本地 `<年份>.json` 含非空 `days`
- **THEN** 直接使用该列表，无需请求该年份。

#### Scenario: 缓存缺失或列表为空

- **WHEN** 缓存缺失或 `days` 为空
- **THEN** 尝试获取年度数据，可写时将完整响应对象保存为 UTF-8 JSON。

### Requirement: 无匹配记录时按星期判断

#### Scenario: 当天无记录

- **WHEN** 可用数据中未找到当天记录
- **THEN** 周一至周五返回类型 0，周末返回类型 1，`code` 为 0，`type.status` 为 1，`holiday` 为空值。

### Requirement: 缓存写入失败不得丢弃已获取的年度记录

#### Scenario: 空缓存目录只读

- **WHEN** 主站或备用站返回有效年度记录，但写入缓存发生文件系统错误
- **THEN** 记录警告并使用已解析的 `days`。2024-10-01 返回类型 2，2024-09-29 返回类型 3，两者 `code` 和 `type.status` 均为 0，保留 `holiday` 详情。

#### Scenario: 恢复写权限

- **WHEN** 目录恢复可写并再次获取该年数据
- **THEN** 写入完整年度文件，后续查询复用非空缓存。
