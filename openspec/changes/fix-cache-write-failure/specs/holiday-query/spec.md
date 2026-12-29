## ADDED Requirements

### Requirement: 缓存写入失败不得丢弃已获取的年度记录

#### Scenario: 空缓存目录只读

- **WHEN** 主站或备用站返回有效年度记录，但写入缓存发生文件系统错误
- **THEN** 记录警告并使用已解析的 `days`。2024-10-01 返回类型 2，2024-09-29 返回类型 3，两者 `code` 和 `type.status` 均为 0，保留 `holiday` 详情。

#### Scenario: 恢复写权限

- **WHEN** 目录恢复可写并再次获取该年数据
- **THEN** 写入完整年度文件，后续查询复用非空缓存。
