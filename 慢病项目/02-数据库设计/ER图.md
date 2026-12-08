---
title: 一期 ER 图
status: 草案待评审
tags:
  - 慢病项目
  - 数据库设计
  - ER图
updated: 2026-12-08
---


# 一期 ER 图

> [!note] 说明
> 图由 `源/schema_def.py` 生成，Mermaid 文本在 `源/mermaid_*.mmd`。Obsidian 内可直接渲染；所有关系均为**逻辑外键**（项目惯例不建物理 FK）。实体内仅列关键列，全部列见 [[完整表结构与关系]]。

## 1. 核心实体关系（概念级）

8 个核心实体：居民、团队、病种纳管关系（聚合根）、任务、服务记录（接触 + 分病种合并画出）、异常、转诊、归档。

![[ER-核心实体.png]]

SVG 版（可缩放）：[[ER-核心实体.svg]]

读图要点：
- **纳管关系是聚合根**：任务、异常、转诊、服务记录都挂在某居民的某病种纳管上，两病共管是两条独立纳管。
- **任务完成 ≠ 正式归档**：任务与归档状态分表，归档挂在分病种服务记录上。
- **异常与转诊独立于随访**：原随访完成或归档，不会关闭异常待办和转诊追踪。
- **任务与异常/转诊的关系用 `cd_task.source_ref` 多态引用**，不在异常/转诊表里反向存任务 ID。

## 2. 全量 ER（25 张表 + sys_user，关键列）

```mermaid
erDiagram
    cd_abnormal {
        bigint id PK
        bigint enrollment_id FK
        bigint source_item_id FK
        tinyint abnormal_type
        bit is_critical
        tinyint status
        bigint owner_user_id FK
        date revisit_due_date
    }
    cd_access_grant {
        bigint id PK
        bigint user_id FK
        bigint resident_id FK
        bigint enrollment_id FK
        tinyint grant_type
        varchar purpose
        datetime valid_to
        tinyint status
    }
    cd_archive_log {
        bigint id PK
        bigint archive_id FK
        tinyint action
        tinyint result
        varchar receipt_ref
        datetime occur_time
        bigint create_user
    }
    cd_archive_record {
        bigint id PK
        bigint item_id FK
        int version_no
        tinyint current_flag
        tinyint status
        varchar receipt_ref
        bigint supersedes_id FK
        bigint owner_user_id FK
    }
    cd_audit_log {
        bigint id PK
        bigint user_id FK
        tinyint action
        varchar object_type
        bigint object_id
        bigint resident_id FK
        tinyint result
        datetime occur_time
    }
    cd_consent {
        bigint id PK
        bigint resident_id FK
        varchar purpose
        tinyint legal_basis
        tinyint consent_status
        date valid_to
    }
    cd_enrollment {
        bigint id PK
        bigint resident_id FK
        tinyint disease_type
        int cycle_no
        tinyint status
        bigint team_id FK
        bigint owner_user_id FK
        tinyint archive_mode
    }
    cd_enrollment_event {
        bigint id PK
        bigint enrollment_id FK
        tinyint event_type
        tinyint from_status
        tinyint to_status
        datetime effective_time
        bigint create_user
        datetime create_time
    }
    cd_handover {
        bigint id PK
        bigint enrollment_id FK
        tinyint object_type
        bigint object_id
        bigint from_user_id FK
        bigint to_user_id FK
        tinyint status
        datetime submit_time
    }
    cd_referral {
        bigint id PK
        bigint enrollment_id FK
        bigint abnormal_id FK
        tinyint direction
        tinyint issue_status
        tinyint receive_status
        tinyint follow_status
        date follow_due_date
    }
    cd_referral_follow {
        bigint id PK
        bigint referral_id FK
        tinyint action_type
        bit is_compliant
        tinyint evidence_type
        datetime action_time
        bigint create_user
    }
    cd_resident {
        bigint id PK
        bigint tenant_id
        varchar archive_no
        varchar name
        date birth_date
        char id_card_hash
        tinyint verify_status
    }
    cd_resident_account {
        bigint id PK
        bigint resident_id FK
        bigint contact_id FK
        tinyint bind_role
        tinyint channel
        tinyint verify_status
    }
    cd_resident_contact {
        bigint id PK
        bigint resident_id FK
        varchar name
        tinyint relation
        bit is_agent
        date agent_valid_to
    }
    cd_resident_dup_suspect {
        bigint id PK
        bigint resident_id_a FK
        bigint resident_id_b FK
        varchar match_basis
        tinyint status
        bigint handled_by FK
    }
    cd_rule_version {
        bigint id PK
        tinyint disease_type
        varchar version_no
        tinyint source_type
        varchar region_code
        date effective_from
        tinyint status
    }
    cd_service_item {
        bigint id PK
        bigint record_id FK
        bigint enrollment_id FK
        tinyint disease_type
        tinyint service_type
        tinyint form_mode
        tinyint item_status
        tinyint result_code
    }
    cd_service_measure {
        bigint id PK
        bigint item_id FK
        varchar measure_code
        tinyint value_state
        decimal value_num
        varchar unit
        tinyint source
        datetime measured_time
    }
    cd_service_record {
        bigint id PK
        bigint resident_id FK
        bigint task_id FK
        tinyint contact_mode
        datetime service_time
        bigint executor_user_id FK
        tinyint record_status
    }
    cd_stat_batch {
        bigint id PK
        tinyint stat_kind
        varchar metric_code
        date period_start
        date period_end
        bigint rule_version_id FK
        int numerator
        int denominator
    }
    cd_stat_batch_item {
        bigint id PK
        bigint batch_id FK
        tinyint subject_type
        bigint subject_id
        tinyint role
        varchar reason
    }
    cd_task {
        bigint id PK
        bigint enrollment_id FK
        tinyint task_type
        varchar plan_key
        date original_due_date
        date current_due_date
        tinyint status
        bigint rule_version_id FK
    }
    cd_task_log {
        bigint id PK
        bigint task_id FK
        tinyint action
        tinyint contact_result
        date from_due_date
        date to_due_date
        datetime occur_time
        bigint create_user
    }
    cd_team {
        bigint id PK
        bigint tenant_id
        varchar name
        bigint leader_user_id FK
        tinyint status
    }
    cd_team_member {
        bigint id PK
        bigint team_id FK
        bigint user_id FK
        tinyint member_role
        bit is_custodian
        date leave_date
    }
    sys_user {
        bigint id PK
    }
    cd_resident ||--o{ cd_resident_contact : "联系人/代理人"
    cd_resident ||--o{ cd_resident_dup_suspect : "疑似重复(A/B)"
    cd_resident ||--o{ cd_consent : "处理依据"
    cd_resident ||--o{ cd_resident_account : "居民端账号"
    cd_resident_contact |o--o{ cd_resident_account : "代理人账号"
    cd_resident ||--o{ cd_enrollment : "病种纳管"
    cd_team ||--o{ cd_team_member : "成员"
    cd_team |o--o{ cd_enrollment : "归属"
    cd_rule_version |o--o{ cd_enrollment : "适用规则"
    cd_enrollment ||--o{ cd_enrollment_event : "事件历史"
    cd_enrollment ||--o{ cd_handover : "责任交接"
    cd_enrollment ||--o{ cd_task : "任务"
    cd_rule_version |o--o{ cd_task : "生成规则"
    cd_task ||--o{ cd_task_log : "动作历史"
    cd_resident ||--o{ cd_service_record : "服务接触"
    cd_task |o--o{ cd_service_record : "完成依据"
    cd_service_record ||--o{ cd_service_item : "分病种"
    cd_enrollment ||--o{ cd_service_item : "纳管"
    cd_service_item ||--o{ cd_service_measure : "指标"
    cd_service_item ||--o{ cd_archive_record : "归档"
    cd_archive_record |o--o| cd_archive_record : "更正版本"
    cd_archive_record ||--o{ cd_archive_log : "核对历史"
    cd_enrollment ||--o{ cd_abnormal : "异常"
    cd_service_item |o--o{ cd_abnormal : "发现于"
    cd_abnormal ||--o{ cd_task : "复访任务(source_ref)"
    cd_abnormal |o--o{ cd_referral : "转诊"
    cd_enrollment ||--o{ cd_referral : "转诊"
    cd_referral ||--o{ cd_task : "追踪/接续任务(source_ref)"
    cd_referral ||--o{ cd_referral_follow : "追踪动作"
    cd_rule_version ||--o{ cd_stat_batch : "口径"
    cd_stat_batch ||--o{ cd_stat_batch_item : "明细"
    cd_resident |o--o{ cd_access_grant : "授权"
    sys_user ||--o{ cd_team_member : "账号"
    sys_user ||--o{ cd_access_grant : "被授权"
    sys_user ||--o{ cd_audit_log : "操作者(逻辑)"
    cd_resident ||--o{ cd_task : "引用:resident_id"
    cd_enrollment ||--o{ cd_archive_record : "引用:enrollment_id"
    cd_resident ||--o{ cd_abnormal : "引用:resident_id"
    cd_resident ||--o{ cd_referral : "引用:resident_id"
    cd_team |o--o{ cd_stat_batch : "引用:team_id"
    cd_enrollment |o--o{ cd_access_grant : "引用:enrollment_id"
    cd_resident |o--o{ cd_audit_log : "引用:resident_id"
```

## 3. 分域 ER

### A 居民与合规

```mermaid
erDiagram
    cd_consent {
        bigint id PK
        bigint resident_id FK
        varchar purpose
        tinyint legal_basis
        tinyint consent_status
        date valid_to
    }
    cd_resident {
        bigint id PK
        bigint tenant_id
        varchar archive_no
        varchar name
        date birth_date
        char id_card_hash
        tinyint verify_status
    }
    cd_resident_account {
        bigint id PK
        bigint resident_id FK
        bigint contact_id FK
        tinyint bind_role
        tinyint channel
        tinyint verify_status
    }
    cd_resident_contact {
        bigint id PK
        bigint resident_id FK
        varchar name
        tinyint relation
        bit is_agent
        date agent_valid_to
    }
    cd_resident_dup_suspect {
        bigint id PK
        bigint resident_id_a FK
        bigint resident_id_b FK
        varchar match_basis
        tinyint status
        bigint handled_by FK
    }
    cd_abnormal {
        bigint id PK
    }
    cd_access_grant {
        bigint id PK
    }
    cd_audit_log {
        bigint id PK
    }
    cd_enrollment {
        bigint id PK
    }
    cd_referral {
        bigint id PK
    }
    cd_service_record {
        bigint id PK
    }
    cd_task {
        bigint id PK
    }
    cd_resident ||--o{ cd_resident_contact : "联系人/代理人"
    cd_resident ||--o{ cd_resident_dup_suspect : "疑似重复(A/B)"
    cd_resident ||--o{ cd_consent : "处理依据"
    cd_resident ||--o{ cd_resident_account : "居民端账号"
    cd_resident_contact |o--o{ cd_resident_account : "代理人账号"
    cd_resident ||--o{ cd_enrollment : "病种纳管"
    cd_resident ||--o{ cd_service_record : "服务接触"
    cd_resident |o--o{ cd_access_grant : "授权"
    cd_resident ||--o{ cd_task : "引用:resident_id"
    cd_resident ||--o{ cd_abnormal : "引用:resident_id"
    cd_resident ||--o{ cd_referral : "引用:resident_id"
    cd_resident |o--o{ cd_audit_log : "引用:resident_id"
```

### B 纳管与责任

```mermaid
erDiagram
    cd_enrollment {
        bigint id PK
        bigint resident_id FK
        tinyint disease_type
        int cycle_no
        tinyint status
        bigint team_id FK
        bigint owner_user_id FK
        tinyint archive_mode
    }
    cd_enrollment_event {
        bigint id PK
        bigint enrollment_id FK
        tinyint event_type
        tinyint from_status
        tinyint to_status
        datetime effective_time
        bigint create_user
        datetime create_time
    }
    cd_handover {
        bigint id PK
        bigint enrollment_id FK
        tinyint object_type
        bigint object_id
        bigint from_user_id FK
        bigint to_user_id FK
        tinyint status
        datetime submit_time
    }
    cd_team {
        bigint id PK
        bigint tenant_id
        varchar name
        bigint leader_user_id FK
        tinyint status
    }
    cd_team_member {
        bigint id PK
        bigint team_id FK
        bigint user_id FK
        tinyint member_role
        bit is_custodian
        date leave_date
    }
    cd_abnormal {
        bigint id PK
    }
    cd_access_grant {
        bigint id PK
    }
    cd_archive_record {
        bigint id PK
    }
    cd_referral {
        bigint id PK
    }
    cd_resident {
        bigint id PK
    }
    cd_rule_version {
        bigint id PK
    }
    cd_service_item {
        bigint id PK
    }
    cd_stat_batch {
        bigint id PK
    }
    cd_task {
        bigint id PK
    }
    sys_user {
        bigint id PK
    }
    cd_resident ||--o{ cd_enrollment : "病种纳管"
    cd_team ||--o{ cd_team_member : "成员"
    cd_team |o--o{ cd_enrollment : "归属"
    cd_rule_version |o--o{ cd_enrollment : "适用规则"
    cd_enrollment ||--o{ cd_enrollment_event : "事件历史"
    cd_enrollment ||--o{ cd_handover : "责任交接"
    cd_enrollment ||--o{ cd_task : "任务"
    cd_enrollment ||--o{ cd_service_item : "纳管"
    cd_enrollment ||--o{ cd_abnormal : "异常"
    cd_enrollment ||--o{ cd_referral : "转诊"
    sys_user ||--o{ cd_team_member : "账号"
    cd_enrollment ||--o{ cd_archive_record : "引用:enrollment_id"
    cd_team |o--o{ cd_stat_batch : "引用:team_id"
    cd_enrollment |o--o{ cd_access_grant : "引用:enrollment_id"
```

### C 任务与规则

```mermaid
erDiagram
    cd_rule_version {
        bigint id PK
        tinyint disease_type
        varchar version_no
        tinyint source_type
        varchar region_code
        date effective_from
        tinyint status
    }
    cd_task {
        bigint id PK
        bigint enrollment_id FK
        tinyint task_type
        varchar plan_key
        date original_due_date
        date current_due_date
        tinyint status
        bigint rule_version_id FK
    }
    cd_task_log {
        bigint id PK
        bigint task_id FK
        tinyint action
        tinyint contact_result
        date from_due_date
        date to_due_date
        datetime occur_time
        bigint create_user
    }
    cd_abnormal {
        bigint id PK
    }
    cd_enrollment {
        bigint id PK
    }
    cd_referral {
        bigint id PK
    }
    cd_resident {
        bigint id PK
    }
    cd_service_record {
        bigint id PK
    }
    cd_stat_batch {
        bigint id PK
    }
    cd_rule_version |o--o{ cd_enrollment : "适用规则"
    cd_enrollment ||--o{ cd_task : "任务"
    cd_rule_version |o--o{ cd_task : "生成规则"
    cd_task ||--o{ cd_task_log : "动作历史"
    cd_task |o--o{ cd_service_record : "完成依据"
    cd_abnormal ||--o{ cd_task : "复访任务(source_ref)"
    cd_referral ||--o{ cd_task : "追踪/接续任务(source_ref)"
    cd_rule_version ||--o{ cd_stat_batch : "口径"
    cd_resident ||--o{ cd_task : "引用:resident_id"
```

### D 服务记录与归档

```mermaid
erDiagram
    cd_archive_log {
        bigint id PK
        bigint archive_id FK
        tinyint action
        tinyint result
        varchar receipt_ref
        datetime occur_time
        bigint create_user
    }
    cd_archive_record {
        bigint id PK
        bigint item_id FK
        int version_no
        tinyint current_flag
        tinyint status
        varchar receipt_ref
        bigint supersedes_id FK
        bigint owner_user_id FK
    }
    cd_service_item {
        bigint id PK
        bigint record_id FK
        bigint enrollment_id FK
        tinyint disease_type
        tinyint service_type
        tinyint form_mode
        tinyint item_status
        tinyint result_code
    }
    cd_service_measure {
        bigint id PK
        bigint item_id FK
        varchar measure_code
        tinyint value_state
        decimal value_num
        varchar unit
        tinyint source
        datetime measured_time
    }
    cd_service_record {
        bigint id PK
        bigint resident_id FK
        bigint task_id FK
        tinyint contact_mode
        datetime service_time
        bigint executor_user_id FK
        tinyint record_status
    }
    cd_abnormal {
        bigint id PK
    }
    cd_enrollment {
        bigint id PK
    }
    cd_resident {
        bigint id PK
    }
    cd_task {
        bigint id PK
    }
    cd_resident ||--o{ cd_service_record : "服务接触"
    cd_task |o--o{ cd_service_record : "完成依据"
    cd_service_record ||--o{ cd_service_item : "分病种"
    cd_enrollment ||--o{ cd_service_item : "纳管"
    cd_service_item ||--o{ cd_service_measure : "指标"
    cd_service_item ||--o{ cd_archive_record : "归档"
    cd_archive_record |o--o| cd_archive_record : "更正版本"
    cd_archive_record ||--o{ cd_archive_log : "核对历史"
    cd_service_item |o--o{ cd_abnormal : "发现于"
    cd_enrollment ||--o{ cd_archive_record : "引用:enrollment_id"
```

### E 异常与转诊

```mermaid
erDiagram
    cd_abnormal {
        bigint id PK
        bigint enrollment_id FK
        bigint source_item_id FK
        tinyint abnormal_type
        bit is_critical
        tinyint status
        bigint owner_user_id FK
        date revisit_due_date
    }
    cd_referral {
        bigint id PK
        bigint enrollment_id FK
        bigint abnormal_id FK
        tinyint direction
        tinyint issue_status
        tinyint receive_status
        tinyint follow_status
        date follow_due_date
    }
    cd_referral_follow {
        bigint id PK
        bigint referral_id FK
        tinyint action_type
        bit is_compliant
        tinyint evidence_type
        datetime action_time
        bigint create_user
    }
    cd_enrollment {
        bigint id PK
    }
    cd_resident {
        bigint id PK
    }
    cd_service_item {
        bigint id PK
    }
    cd_task {
        bigint id PK
    }
    cd_enrollment ||--o{ cd_abnormal : "异常"
    cd_service_item |o--o{ cd_abnormal : "发现于"
    cd_abnormal ||--o{ cd_task : "复访任务(source_ref)"
    cd_abnormal |o--o{ cd_referral : "转诊"
    cd_enrollment ||--o{ cd_referral : "转诊"
    cd_referral ||--o{ cd_task : "追踪/接续任务(source_ref)"
    cd_referral ||--o{ cd_referral_follow : "追踪动作"
    cd_resident ||--o{ cd_abnormal : "引用:resident_id"
    cd_resident ||--o{ cd_referral : "引用:resident_id"
```

### F 统计与审计

```mermaid
erDiagram
    cd_access_grant {
        bigint id PK
        bigint user_id FK
        bigint resident_id FK
        bigint enrollment_id FK
        tinyint grant_type
        varchar purpose
        datetime valid_to
        tinyint status
    }
    cd_audit_log {
        bigint id PK
        bigint user_id FK
        tinyint action
        varchar object_type
        bigint object_id
        bigint resident_id FK
        tinyint result
        datetime occur_time
    }
    cd_stat_batch {
        bigint id PK
        tinyint stat_kind
        varchar metric_code
        date period_start
        date period_end
        bigint rule_version_id FK
        int numerator
        int denominator
    }
    cd_stat_batch_item {
        bigint id PK
        bigint batch_id FK
        tinyint subject_type
        bigint subject_id
        tinyint role
        varchar reason
    }
    cd_enrollment {
        bigint id PK
    }
    cd_resident {
        bigint id PK
    }
    cd_rule_version {
        bigint id PK
    }
    cd_team {
        bigint id PK
    }
    sys_user {
        bigint id PK
    }
    cd_rule_version ||--o{ cd_stat_batch : "口径"
    cd_stat_batch ||--o{ cd_stat_batch_item : "明细"
    cd_resident |o--o{ cd_access_grant : "授权"
    sys_user ||--o{ cd_access_grant : "被授权"
    sys_user ||--o{ cd_audit_log : "操作者(逻辑)"
    cd_team |o--o{ cd_stat_batch : "引用:team_id"
    cd_enrollment |o--o{ cd_access_grant : "引用:enrollment_id"
    cd_resident |o--o{ cd_audit_log : "引用:resident_id"
```

## 4. 关系清单

见 [[完整表结构与关系#1. 关系总表（外键列 → 被引用表）]]。
