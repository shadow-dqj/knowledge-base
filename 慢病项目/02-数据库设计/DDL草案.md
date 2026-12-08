---
title: 一期 MySQL DDL 草案
status: 草案待评审
tags:
  - 慢病项目
  - 数据库设计
  - DDL
updated: 2026-12-08
---

# 一期 MySQL DDL 草案

> [!warning] 草案，勿直接入库
> 本文件由 `源/build.py` 生成（同目录 `源/ddl_mysql_draft.sql`）。尚未经评审，也**未在真实 MySQL 上执行**；仅用 sqlglot（mysql 方言）解析确认 24 条 CREATE TABLE 语法可解析。
> 落地时按 [[新表落地清单]] 放入 Liquibase，并同步提供 PostgreSQL 版本。

```sql
-- liquibase formatted sql

-- changeset chronic:1
-- comment 慢病管理一期表结构（草案，未评审，勿直接入库）

-- ───── A 居民与合规 ─────
CREATE TABLE IF NOT EXISTS `cd_resident` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `archive_no` varchar(64) DEFAULT NULL COMMENT '权威档案标识（公卫档案号）',
    `name` varchar(50) NOT NULL COMMENT '姓名',
    `gender` tinyint UNSIGNED NOT NULL DEFAULT 0 COMMENT '性别（0：未知；1：男；2：女）',
    `birth_date` date NOT NULL COMMENT '出生日期',
    `id_card_enc` varchar(256) DEFAULT NULL COMMENT '身份证号（字段加密）',
    `id_card_hash` char(64) DEFAULT NULL COMMENT '身份证号匹配摘要（HMAC-SHA256，不可逆）',
    `phone_enc` varchar(256) DEFAULT NULL COMMENT '联系电话（字段加密）',
    `phone_tail` char(4) DEFAULT NULL COMMENT '电话尾号（展示与粗匹配）',
    `address` varchar(200) DEFAULT NULL COMMENT '居住地（街道级）',
    `source_system` varchar(50) DEFAULT NULL COMMENT '档案来源系统',
    `verify_status` tinyint UNSIGNED NOT NULL DEFAULT 1 COMMENT '核验状态（1：待核验；2：已关联；3：身份争议冻结）',
    `verified_by` bigint DEFAULT NULL COMMENT '核验人',
    `verified_time` datetime DEFAULT NULL COMMENT '核验时间',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    `update_user` bigint DEFAULT NULL COMMENT '修改人',
    `update_time` datetime DEFAULT NULL COMMENT '修改时间',
    `deleted` bigint NOT NULL DEFAULT 0 COMMENT '是否已删除（0：否；id：是）',
    PRIMARY KEY (`id`),
    UNIQUE INDEX `uk_tenant_archive_no`(`tenant_id`, `archive_no`, `deleted`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_id_card_hash`(`tenant_id`, `id_card_hash`),
    INDEX `idx_name_birth`(`name`, `birth_date`),
    INDEX `idx_create_user`(`create_user`),
    INDEX `idx_update_user`(`update_user`),
    INDEX `idx_deleted`(`deleted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='居民主档表';

CREATE TABLE IF NOT EXISTS `cd_resident_contact` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `resident_id` bigint NOT NULL COMMENT '居民ID',
    `name` varchar(50) NOT NULL COMMENT '姓名',
    `relation` tinyint UNSIGNED NOT NULL DEFAULT 4 COMMENT '关系（1：配偶；2：子女；3：父母；4：其他）',
    `phone_enc` varchar(256) DEFAULT NULL COMMENT '联系电话（字段加密）',
    `is_agent` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否授权代理人',
    `agent_scope` varchar(200) DEFAULT NULL COMMENT '代理范围',
    `agent_valid_from` date DEFAULT NULL COMMENT '代理起始日',
    `agent_valid_to` date DEFAULT NULL COMMENT '代理截止日',
    `evidence_ref` varchar(200) DEFAULT NULL COMMENT '授权凭证引用',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    `update_user` bigint DEFAULT NULL COMMENT '修改人',
    `update_time` datetime DEFAULT NULL COMMENT '修改时间',
    `deleted` bigint NOT NULL DEFAULT 0 COMMENT '是否已删除（0：否；id：是）',
    PRIMARY KEY (`id`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_resident_id`(`resident_id`),
    INDEX `idx_create_user`(`create_user`),
    INDEX `idx_update_user`(`update_user`),
    INDEX `idx_deleted`(`deleted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='居民联系人/代理人表';

CREATE TABLE IF NOT EXISTS `cd_resident_dup_suspect` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `resident_id_a` bigint NOT NULL COMMENT '居民A',
    `resident_id_b` bigint NOT NULL COMMENT '居民B',
    `match_basis` varchar(200) DEFAULT NULL COMMENT '匹配依据（如同名同龄、电话尾号相同）',
    `status` tinyint UNSIGNED NOT NULL DEFAULT 1 COMMENT '状态（1：待核验；2：确认不同人；3：确认同一人待合并；4：已人工合并）',
    `handled_by` bigint DEFAULT NULL COMMENT '核验人',
    `handled_time` datetime DEFAULT NULL COMMENT '核验时间',
    `handle_remark` varchar(200) DEFAULT NULL COMMENT '核验说明',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    `update_user` bigint DEFAULT NULL COMMENT '修改人',
    `update_time` datetime DEFAULT NULL COMMENT '修改时间',
    `deleted` bigint NOT NULL DEFAULT 0 COMMENT '是否已删除（0：否；id：是）',
    PRIMARY KEY (`id`),
    UNIQUE INDEX `uk_pair`(`resident_id_a`, `resident_id_b`, `deleted`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_status`(`tenant_id`, `status`),
    INDEX `idx_create_user`(`create_user`),
    INDEX `idx_update_user`(`update_user`),
    INDEX `idx_deleted`(`deleted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='疑似重复居民表';

CREATE TABLE IF NOT EXISTS `cd_consent` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `resident_id` bigint NOT NULL COMMENT '居民ID',
    `purpose` varchar(100) NOT NULL COMMENT '处理目的',
    `legal_basis` tinyint UNSIGNED NOT NULL COMMENT '合法依据（1：个人同意；2：法定职责；3：其他法定依据）',
    `consent_status` tinyint UNSIGNED NOT NULL DEFAULT 1 COMMENT '状态（1：有效；2：已撤回；3：已过期）',
    `consent_time` datetime DEFAULT NULL COMMENT '取得时间',
    `withdraw_time` datetime DEFAULT NULL COMMENT '撤回时间',
    `valid_to` date DEFAULT NULL COMMENT '有效期至',
    `scope` varchar(500) DEFAULT NULL COMMENT '字段范围与接收方',
    `evidence_ref` varchar(200) DEFAULT NULL COMMENT '同意书凭证引用',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    `update_user` bigint DEFAULT NULL COMMENT '修改人',
    `update_time` datetime DEFAULT NULL COMMENT '修改时间',
    `deleted` bigint NOT NULL DEFAULT 0 COMMENT '是否已删除（0：否；id：是）',
    PRIMARY KEY (`id`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_resident_purpose`(`resident_id`, `purpose`),
    INDEX `idx_create_user`(`create_user`),
    INDEX `idx_update_user`(`update_user`),
    INDEX `idx_deleted`(`deleted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='个人信息处理依据表';


-- ───── B 纳管与责任 ─────
CREATE TABLE IF NOT EXISTS `cd_team` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `name` varchar(50) NOT NULL COMMENT '团队名称',
    `leader_user_id` bigint DEFAULT NULL COMMENT '团队负责人（公卫负责人）',
    `status` tinyint UNSIGNED NOT NULL DEFAULT 1 COMMENT '状态（1：启用；2：停用）',
    `description` varchar(200) DEFAULT NULL COMMENT '描述',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    `update_user` bigint DEFAULT NULL COMMENT '修改人',
    `update_time` datetime DEFAULT NULL COMMENT '修改时间',
    `deleted` bigint NOT NULL DEFAULT 0 COMMENT '是否已删除（0：否；id：是）',
    PRIMARY KEY (`id`),
    UNIQUE INDEX `uk_tenant_name`(`tenant_id`, `name`, `deleted`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_create_user`(`create_user`),
    INDEX `idx_update_user`(`update_user`),
    INDEX `idx_deleted`(`deleted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='随访团队表';

CREATE TABLE IF NOT EXISTS `cd_team_member` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `team_id` bigint NOT NULL COMMENT '团队ID',
    `user_id` bigint NOT NULL COMMENT '用户ID',
    `member_role` tinyint UNSIGNED NOT NULL COMMENT '成员角色（1：家庭医生；2：护士；3：公卫负责人；4：随访成员）',
    `can_custody` bit(1) NOT NULL DEFAULT b'0' COMMENT '具备代管资格',
    `join_date` date NOT NULL COMMENT '加入日期',
    `leave_date` date DEFAULT NULL COMMENT '离开日期',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    `update_user` bigint DEFAULT NULL COMMENT '修改人',
    `update_time` datetime DEFAULT NULL COMMENT '修改时间',
    `deleted` bigint NOT NULL DEFAULT 0 COMMENT '是否已删除（0：否；id：是）',
    PRIMARY KEY (`id`),
    UNIQUE INDEX `uk_team_user`(`team_id`, `user_id`, `deleted`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_user_id`(`user_id`),
    INDEX `idx_create_user`(`create_user`),
    INDEX `idx_update_user`(`update_user`),
    INDEX `idx_deleted`(`deleted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='团队成员表';

CREATE TABLE IF NOT EXISTS `cd_enrollment` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `resident_id` bigint NOT NULL COMMENT '居民ID',
    `disease_type` tinyint UNSIGNED NOT NULL COMMENT '病种（1：原发性高血压；2：2型糖尿病）',
    `cycle_no` int UNSIGNED NOT NULL DEFAULT 1 COMMENT '纳管轮次（复纳递增）',
    `status` tinyint UNSIGNED NOT NULL DEFAULT 1 COMMENT '状态（1：待核验；2：在管；3：暂停；4：转出；5：退出）',
    `team_id` bigint DEFAULT NULL COMMENT '归属团队',
    `owner_user_id` bigint DEFAULT NULL COMMENT '责任人',
    `custodian_user_id` bigint DEFAULT NULL COMMENT '代管人',
    `diagnosis_evidence_ref` varchar(200) DEFAULT NULL COMMENT '确诊依据引用',
    `diagnosis_date` date DEFAULT NULL COMMENT '确诊日期',
    `source` tinyint UNSIGNED NOT NULL DEFAULT 2 COMMENT '来源（1：名册导入；2：新建核验；3：转入）',
    `service_org_name` varchar(100) DEFAULT NULL COMMENT '服务机构',
    `archive_mode` tinyint UNSIGNED NOT NULL DEFAULT 2 COMMENT '归档模式（1：授权写回；2：仅任务追踪）',
    `risk_grade` tinyint UNSIGNED DEFAULT NULL COMMENT '分级（1：绿；2：黄；3：红），规则由机构确认',
    `rule_version_id` bigint DEFAULT NULL COMMENT '适用规则版本',
    `start_date` date DEFAULT NULL COMMENT '纳管起始日',
    `end_date` date DEFAULT NULL COMMENT '纳管结束日',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    `update_user` bigint DEFAULT NULL COMMENT '修改人',
    `update_time` datetime DEFAULT NULL COMMENT '修改时间',
    `deleted` bigint NOT NULL DEFAULT 0 COMMENT '是否已删除（0：否；id：是）',
    PRIMARY KEY (`id`),
    UNIQUE INDEX `uk_resident_disease_cycle`(`resident_id`, `disease_type`, `cycle_no`, `deleted`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_team_status`(`team_id`, `status`),
    INDEX `idx_owner_status`(`owner_user_id`, `status`),
    INDEX `idx_create_user`(`create_user`),
    INDEX `idx_update_user`(`update_user`),
    INDEX `idx_deleted`(`deleted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='病种纳管关系表';

CREATE TABLE IF NOT EXISTS `cd_enrollment_event` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `enrollment_id` bigint NOT NULL COMMENT '纳管ID',
    `event_type` tinyint UNSIGNED NOT NULL COMMENT '事件（1：启动；2：暂停；3：恢复；4：转入；5：转出；6：退出；7：责任变更；8：分级调整）',
    `from_status` tinyint UNSIGNED DEFAULT NULL COMMENT '原状态',
    `to_status` tinyint UNSIGNED DEFAULT NULL COMMENT '新状态',
    `effective_time` datetime NOT NULL COMMENT '业务生效时间',
    `reason` varchar(200) DEFAULT NULL COMMENT '原因',
    `source` tinyint UNSIGNED NOT NULL COMMENT '来源（1：正式名册；2：凭证；3：人工核实）',
    `evidence_ref` varchar(200) DEFAULT NULL COMMENT '证据引用',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    PRIMARY KEY (`id`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_enrollment_time`(`enrollment_id`, `effective_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='纳管事件历史表';

CREATE TABLE IF NOT EXISTS `cd_handover` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `enrollment_id` bigint NOT NULL COMMENT '纳管ID',
    `handover_type` tinyint UNSIGNED NOT NULL COMMENT '类型（1：转派；2：代管）',
    `from_user_id` bigint NOT NULL COMMENT '原经办人',
    `to_user_id` bigint NOT NULL COMMENT '接收人',
    `status` tinyint UNSIGNED NOT NULL DEFAULT 1 COMMENT '状态（1：待签收；2：已签收；3：已拒绝；4：已撤回；5：超时升级）',
    `reason` varchar(200) DEFAULT NULL COMMENT '交接原因',
    `submit_time` datetime NOT NULL COMMENT '发起时间',
    `confirm_time` datetime DEFAULT NULL COMMENT '签收时间',
    `escalated_to` bigint DEFAULT NULL COMMENT '升级接手人（公卫负责人）',
    `end_time` datetime DEFAULT NULL COMMENT '代管结束时间',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    `update_user` bigint DEFAULT NULL COMMENT '修改人',
    `update_time` datetime DEFAULT NULL COMMENT '修改时间',
    `deleted` bigint NOT NULL DEFAULT 0 COMMENT '是否已删除（0：否；id：是）',
    PRIMARY KEY (`id`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_to_status`(`to_user_id`, `status`),
    INDEX `idx_enrollment_id`(`enrollment_id`),
    INDEX `idx_create_user`(`create_user`),
    INDEX `idx_update_user`(`update_user`),
    INDEX `idx_deleted`(`deleted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='责任交接表';


-- ───── C 任务与规则 ─────
CREATE TABLE IF NOT EXISTS `cd_rule_version` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `disease_type` tinyint UNSIGNED NOT NULL COMMENT '病种（1：原发性高血压；2：2型糖尿病）',
    `version_no` varchar(30) NOT NULL COMMENT '版本号',
    `rule_name` varchar(100) NOT NULL COMMENT '规则名称',
    `source_type` tinyint UNSIGNED NOT NULL COMMENT '来源（1：国家基线；2：地方规则；3：机构确认）',
    `region_code` varchar(12) DEFAULT NULL COMMENT '适用地区编码',
    `rule_content` json NOT NULL COMMENT '规则内容（频次、分级、阈值、计时起点、有效性条件）',
    `effective_from` date NOT NULL COMMENT '生效日',
    `effective_to` date DEFAULT NULL COMMENT '失效日',
    `status` tinyint UNSIGNED NOT NULL DEFAULT 1 COMMENT '状态（1：草稿；2：生效；3：停用）',
    `approved_by` bigint DEFAULT NULL COMMENT '确认人',
    `approved_time` datetime DEFAULT NULL COMMENT '确认时间',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    `update_user` bigint DEFAULT NULL COMMENT '修改人',
    `update_time` datetime DEFAULT NULL COMMENT '修改时间',
    `deleted` bigint NOT NULL DEFAULT 0 COMMENT '是否已删除（0：否；id：是）',
    PRIMARY KEY (`id`),
    UNIQUE INDEX `uk_disease_version`(`tenant_id`, `disease_type`, `version_no`, `deleted`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_create_user`(`create_user`),
    INDEX `idx_update_user`(`update_user`),
    INDEX `idx_deleted`(`deleted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='规则版本表';

CREATE TABLE IF NOT EXISTS `cd_task` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `enrollment_id` bigint NOT NULL COMMENT '纳管ID',
    `resident_id` bigint NOT NULL COMMENT '居民ID（冗余便于查询）',
    `disease_type` tinyint UNSIGNED NOT NULL COMMENT '病种（冗余）',
    `task_type` tinyint UNSIGNED NOT NULL COMMENT '类型（1：常规随访；2：年度体检；3：血糖检测；4：异常复访；5：转诊追踪；6：归档核对；7：纳管核验）',
    `plan_key` varchar(64) NOT NULL COMMENT '计划实例键（如 2027-Q1；异常/转诊类为对应ID），防重复生成',
    `original_due_date` date NOT NULL COMMENT '原到期日（不可覆盖）',
    `current_due_date` date NOT NULL COMMENT '当前到期日（改约后）',
    `status` tinyint UNSIGNED NOT NULL DEFAULT 1 COMMENT '状态（1：待分派；2：待处理；3：跟进中；4：已完成；5：已取消）',
    `owner_user_id` bigint DEFAULT NULL COMMENT '责任人',
    `custodian_user_id` bigint DEFAULT NULL COMMENT '代管人',
    `source_ref_type` tinyint UNSIGNED DEFAULT NULL COMMENT '来源类型（1：异常；2：转诊；3：服务记录；4：归档）',
    `source_ref_id` bigint DEFAULT NULL COMMENT '来源ID',
    `service_record_id` bigint DEFAULT NULL COMMENT '完成所依据的服务记录',
    `completed_time` datetime DEFAULT NULL COMMENT '服务发生时间（按事实，非点击时间）',
    `cancel_reason` varchar(200) DEFAULT NULL COMMENT '取消原因',
    `rule_version_id` bigint DEFAULT NULL COMMENT '生成所用规则版本',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    `update_user` bigint DEFAULT NULL COMMENT '修改人',
    `update_time` datetime DEFAULT NULL COMMENT '修改时间',
    `deleted` bigint NOT NULL DEFAULT 0 COMMENT '是否已删除（0：否；id：是）',
    PRIMARY KEY (`id`),
    UNIQUE INDEX `uk_enrollment_type_plan`(`enrollment_id`, `task_type`, `plan_key`, `deleted`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_owner_status_due`(`owner_user_id`, `status`, `current_due_date`),
    INDEX `idx_tenant_status_due`(`tenant_id`, `status`, `current_due_date`),
    INDEX `idx_resident_id`(`resident_id`),
    INDEX `idx_create_user`(`create_user`),
    INDEX `idx_update_user`(`update_user`),
    INDEX `idx_deleted`(`deleted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='随访任务表';

CREATE TABLE IF NOT EXISTS `cd_task_log` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `task_id` bigint NOT NULL COMMENT '任务ID',
    `action` tinyint UNSIGNED NOT NULL COMMENT '动作（1：生成；2：分派；3：转派；4：改约；5：联系尝试；6：完成；7：取消；8：重开；9：升级）',
    `contact_result` tinyint UNSIGNED DEFAULT NULL COMMENT '联系结果（1：未接通；2：拒访；3：改约；4：爽约；5：迁出；6：死亡）',
    `from_due_date` date DEFAULT NULL COMMENT '改约前到期日',
    `to_due_date` date DEFAULT NULL COMMENT '改约后到期日',
    `from_user_id` bigint DEFAULT NULL COMMENT '原责任人',
    `to_user_id` bigint DEFAULT NULL COMMENT '新责任人',
    `reason` varchar(200) DEFAULT NULL COMMENT '原因（不含临床详情）',
    `occur_time` datetime NOT NULL COMMENT '业务发生时间',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    PRIMARY KEY (`id`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_task_time`(`task_id`, `occur_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='任务动作历史表';


-- ───── D 服务记录与归档 ─────
CREATE TABLE IF NOT EXISTS `cd_service_record` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `resident_id` bigint NOT NULL COMMENT '居民ID',
    `task_id` bigint DEFAULT NULL COMMENT '关联任务',
    `contact_mode` tinyint UNSIGNED NOT NULL COMMENT '方式（1：面对面；2：电话；3：上门；4：线上；5：门诊）',
    `service_time` datetime NOT NULL COMMENT '服务发生时间',
    `place` varchar(100) DEFAULT NULL COMMENT '地点',
    `executor_user_id` bigint NOT NULL COMMENT '执行人',
    `record_status` tinyint UNSIGNED NOT NULL DEFAULT 1 COMMENT '状态（1：草稿；2：已确认服务）',
    `confirmed_by` bigint DEFAULT NULL COMMENT '确认人（有资质人员）',
    `confirmed_time` datetime DEFAULT NULL COMMENT '确认时间',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    `update_user` bigint DEFAULT NULL COMMENT '修改人',
    `update_time` datetime DEFAULT NULL COMMENT '修改时间',
    `deleted` bigint NOT NULL DEFAULT 0 COMMENT '是否已删除（0：否；id：是）',
    PRIMARY KEY (`id`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_resident_time`(`resident_id`, `service_time`),
    INDEX `idx_task_id`(`task_id`),
    INDEX `idx_create_user`(`create_user`),
    INDEX `idx_update_user`(`update_user`),
    INDEX `idx_deleted`(`deleted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='服务接触表';

CREATE TABLE IF NOT EXISTS `cd_service_item` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `record_id` bigint NOT NULL COMMENT '服务接触ID',
    `enrollment_id` bigint NOT NULL COMMENT '纳管ID',
    `disease_type` tinyint UNSIGNED NOT NULL COMMENT '病种（冗余）',
    `service_type` tinyint UNSIGNED NOT NULL COMMENT '服务类型（1：随访；2：年度体检；3：血糖检测）',
    `form_mode` tinyint UNSIGNED NOT NULL COMMENT '表单模式（1：写回完整表单；2：仅登记结果）',
    `item_status` tinyint UNSIGNED NOT NULL DEFAULT 1 COMMENT '状态（1：草稿；2：已确认；3：已作废）',
    `result_code` tinyint UNSIGNED NOT NULL DEFAULT 2 COMMENT '结果（1：满足完整性；2：待补全；3：已登记待核验）',
    `missing_fields` varchar(500) DEFAULT NULL COMMENT '缺项清单（字段编码）',
    `conclusion_code` tinyint UNSIGNED DEFAULT NULL COMMENT '结论（1：控制满意；2：控制不满意；3：发现异常）',
    `form_data` json DEFAULT NULL COMMENT '规范表单内容（仅写回模式；不用于追踪模式）',
    `next_follow_date` date DEFAULT NULL COMMENT '下次随访日期',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    `update_user` bigint DEFAULT NULL COMMENT '修改人',
    `update_time` datetime DEFAULT NULL COMMENT '修改时间',
    `deleted` bigint NOT NULL DEFAULT 0 COMMENT '是否已删除（0：否；id：是）',
    PRIMARY KEY (`id`),
    UNIQUE INDEX `uk_record_disease_service`(`record_id`, `disease_type`, `service_type`, `deleted`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_enrollment_id`(`enrollment_id`),
    INDEX `idx_create_user`(`create_user`),
    INDEX `idx_update_user`(`update_user`),
    INDEX `idx_deleted`(`deleted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='分病种服务记录表';

CREATE TABLE IF NOT EXISTS `cd_service_measure` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `item_id` bigint NOT NULL COMMENT '分病种服务记录ID',
    `measure_code` varchar(30) NOT NULL COMMENT '指标编码（SBP/DBP/FBG/WEIGHT/WAIST/HR…）',
    `value_state` tinyint UNSIGNED NOT NULL DEFAULT 1 COMMENT '取值状态（1：已测量；2：缺测；3：无法获取；4：未询问）',
    `value_num` decimal(8,2) DEFAULT NULL COMMENT '数值（仅已测量时有值）',
    `unit` varchar(10) DEFAULT NULL COMMENT '单位',
    `source` tinyint UNSIGNED NOT NULL DEFAULT 1 COMMENT '来源（1：现场测量；2：居民自报；3：设备）',
    `measured_time` datetime DEFAULT NULL COMMENT '测量时间',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    `update_user` bigint DEFAULT NULL COMMENT '修改人',
    `update_time` datetime DEFAULT NULL COMMENT '修改时间',
    `deleted` bigint NOT NULL DEFAULT 0 COMMENT '是否已删除（0：否；id：是）',
    PRIMARY KEY (`id`),
    UNIQUE INDEX `uk_item_measure`(`item_id`, `measure_code`, `deleted`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_create_user`(`create_user`),
    INDEX `idx_update_user`(`update_user`),
    INDEX `idx_deleted`(`deleted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='服务指标表';

CREATE TABLE IF NOT EXISTS `cd_archive_record` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `item_id` bigint NOT NULL COMMENT '分病种服务记录ID',
    `enrollment_id` bigint NOT NULL COMMENT '纳管ID',
    `version_no` int UNSIGNED NOT NULL DEFAULT 1 COMMENT '版本号（更正递增）',
    `is_current` bit(1) NOT NULL DEFAULT b'1' COMMENT '是否当前有效版本',
    `archive_mode` tinyint UNSIGNED NOT NULL COMMENT '归档模式（1：授权写回；2：仅任务追踪）',
    `target_system` varchar(50) DEFAULT NULL COMMENT '正式档案系统',
    `status` tinyint UNSIGNED NOT NULL DEFAULT 1 COMMENT '状态（1：未提交；2：待确认；3：已归档；4：已拒绝；5：结果未知；6：待核验）',
    `receipt_ref` varchar(100) DEFAULT NULL COMMENT '受理号/凭证引用',
    `submit_time` datetime DEFAULT NULL COMMENT '提交时间',
    `confirm_time` datetime DEFAULT NULL COMMENT '确认时间',
    `confirm_by` bigint DEFAULT NULL COMMENT '确认人',
    `reject_reason` varchar(200) DEFAULT NULL COMMENT '拒绝原因',
    `supersedes_id` bigint DEFAULT NULL COMMENT '被更正的旧版本',
    `correction_reason` varchar(200) DEFAULT NULL COMMENT '更正原因',
    `owner_user_id` bigint DEFAULT NULL COMMENT '核对责任人',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    `update_user` bigint DEFAULT NULL COMMENT '修改人',
    `update_time` datetime DEFAULT NULL COMMENT '修改时间',
    `deleted` bigint NOT NULL DEFAULT 0 COMMENT '是否已删除（0：否；id：是）',
    PRIMARY KEY (`id`),
    UNIQUE INDEX `uk_item_version`(`item_id`, `version_no`, `deleted`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_status_owner`(`tenant_id`, `status`, `owner_user_id`),
    INDEX `idx_create_user`(`create_user`),
    INDEX `idx_update_user`(`update_user`),
    INDEX `idx_deleted`(`deleted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='归档状态表';

CREATE TABLE IF NOT EXISTS `cd_archive_log` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `archive_id` bigint NOT NULL COMMENT '归档ID',
    `action` tinyint UNSIGNED NOT NULL COMMENT '动作（1：提交；2：对账；3：人工核查；4：重试；5：补录确认；6：更正；7：凭证关联）',
    `result` tinyint UNSIGNED NOT NULL COMMENT '结果（1：成功；2：失败；3：未知）',
    `receipt_ref` varchar(100) DEFAULT NULL COMMENT '受理号/凭证引用',
    `reason` varchar(200) DEFAULT NULL COMMENT '说明（不含临床详情）',
    `occur_time` datetime NOT NULL COMMENT '发生时间',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    PRIMARY KEY (`id`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_archive_time`(`archive_id`, `occur_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='归档核对历史表';


-- ───── E 异常与转诊 ─────
CREATE TABLE IF NOT EXISTS `cd_abnormal` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `enrollment_id` bigint NOT NULL COMMENT '纳管ID',
    `resident_id` bigint NOT NULL COMMENT '居民ID（冗余）',
    `disease_type` tinyint UNSIGNED NOT NULL COMMENT '病种（冗余）',
    `source_item_id` bigint DEFAULT NULL COMMENT '发现于哪次服务',
    `abnormal_type` tinyint UNSIGNED NOT NULL COMMENT '类型（1：控制不满意；2：药物不良反应；3：危急情形；4：其他）',
    `is_critical` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否危急（系统不作为唯一通知通道）',
    `confirmed_by` bigint NOT NULL COMMENT '确认人（有资质人员）',
    `confirmed_time` datetime NOT NULL COMMENT '确认时间',
    `disposal_action` varchar(500) DEFAULT NULL COMMENT '已采取行动',
    `status` tinyint UNSIGNED NOT NULL DEFAULT 1 COMMENT '状态（1：待处置；2：复访中；3：已转诊；4：已结案）',
    `owner_user_id` bigint DEFAULT NULL COMMENT '责任人',
    `revisit_due_date` date DEFAULT NULL COMMENT '复访期限',
    `revisit_task_id` bigint DEFAULT NULL COMMENT '复访任务',
    `close_result` tinyint UNSIGNED DEFAULT NULL COMMENT '结案结果（1：已处置；2：转诊接续；3：无需处置）',
    `closed_by` bigint DEFAULT NULL COMMENT '结案人',
    `closed_time` datetime DEFAULT NULL COMMENT '结案时间',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    `update_user` bigint DEFAULT NULL COMMENT '修改人',
    `update_time` datetime DEFAULT NULL COMMENT '修改时间',
    `deleted` bigint NOT NULL DEFAULT 0 COMMENT '是否已删除（0：否；id：是）',
    PRIMARY KEY (`id`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_owner_status`(`owner_user_id`, `status`),
    INDEX `idx_enrollment_id`(`enrollment_id`),
    INDEX `idx_create_user`(`create_user`),
    INDEX `idx_update_user`(`update_user`),
    INDEX `idx_deleted`(`deleted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='异常事件表';

CREATE TABLE IF NOT EXISTS `cd_referral` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `enrollment_id` bigint NOT NULL COMMENT '纳管ID',
    `resident_id` bigint NOT NULL COMMENT '居民ID（冗余）',
    `disease_type` tinyint UNSIGNED NOT NULL COMMENT '病种（冗余）',
    `abnormal_id` bigint DEFAULT NULL COMMENT '关联异常',
    `direction` tinyint UNSIGNED NOT NULL DEFAULT 1 COMMENT '方向（1：上转；2：下转）',
    `target_org_name` varchar(100) DEFAULT NULL COMMENT '接诊机构',
    `target_dept` varchar(100) DEFAULT NULL COMMENT '接诊科室',
    `reason` varchar(200) DEFAULT NULL COMMENT '转诊原因（不含临床详情）',
    `issue_status` tinyint UNSIGNED NOT NULL DEFAULT 1 COMMENT '发出状态（1：待发出；2：已发出；3：已撤回）',
    `issued_time` datetime DEFAULT NULL COMMENT '发出时间',
    `receive_status` tinyint UNSIGNED NOT NULL DEFAULT 1 COMMENT '对端接诊（1：未知；2：已联系；3：已接诊；4：拒收；5：失联）',
    `receive_evidence_type` tinyint UNSIGNED DEFAULT NULL COMMENT '接诊证据类型（1：电子回执；2：人工证据）',
    `receive_evidence_ref` varchar(200) DEFAULT NULL COMMENT '接诊证据引用/来源',
    `receive_time` datetime DEFAULT NULL COMMENT '接诊时间',
    `follow_status` tinyint UNSIGNED NOT NULL DEFAULT 1 COMMENT '基层跟进（1：待追踪；2：追踪中；3：已处置）',
    `follow_due_date` date DEFAULT NULL COMMENT '基层追踪期限（起点与边界由机构确认）',
    `signoff_status` tinyint UNSIGNED NOT NULL DEFAULT 0 COMMENT '下转签收（0：不适用；1：待签收；2：已签收）',
    `continuation_task_id` bigint DEFAULT NULL COMMENT '接续随访任务',
    `owner_user_id` bigint DEFAULT NULL COMMENT '责任人',
    `closed_time` datetime DEFAULT NULL COMMENT '人工结案时间',
    `close_remark` varchar(200) DEFAULT NULL COMMENT '结案说明',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    `update_user` bigint DEFAULT NULL COMMENT '修改人',
    `update_time` datetime DEFAULT NULL COMMENT '修改时间',
    `deleted` bigint NOT NULL DEFAULT 0 COMMENT '是否已删除（0：否；id：是）',
    PRIMARY KEY (`id`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_owner_follow`(`owner_user_id`, `follow_status`, `follow_due_date`),
    INDEX `idx_enrollment_id`(`enrollment_id`),
    INDEX `idx_create_user`(`create_user`),
    INDEX `idx_update_user`(`update_user`),
    INDEX `idx_deleted`(`deleted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='转诊追踪表';

CREATE TABLE IF NOT EXISTS `cd_referral_follow` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `referral_id` bigint NOT NULL COMMENT '转诊ID',
    `action_type` tinyint UNSIGNED NOT NULL COMMENT '动作（1：联系对端；2：联系居民；3：催办；4：登记回执；5：登记人工证据；6：超时升级；7：撤回；8：下转签收；9：接续安排）',
    `is_compliant` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否合规追踪动作（计入及时率分子）',
    `result` varchar(200) DEFAULT NULL COMMENT '结果（不含临床详情）',
    `evidence_type` tinyint UNSIGNED DEFAULT NULL COMMENT '证据类型（1：电子回执；2：人工证据）',
    `evidence_ref` varchar(200) DEFAULT NULL COMMENT '证据引用',
    `action_time` datetime NOT NULL COMMENT '动作发生时间',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    PRIMARY KEY (`id`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_referral_time`(`referral_id`, `action_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='转诊追踪动作表';


-- ───── F 统计与审计 ─────
CREATE TABLE IF NOT EXISTS `cd_stat_batch` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `stat_kind` tinyint UNSIGNED NOT NULL COMMENT '类型（1：运营统计；2：公卫正式统计）',
    `metric_code` varchar(40) NOT NULL COMMENT '指标（ON_TIME_RATE/REFERRAL_FOLLOW_RATE/MANAGE_RATE/CONTROL_RATE…）',
    `disease_type` tinyint UNSIGNED DEFAULT NULL COMMENT '病种（空表示全部）',
    `team_id` bigint DEFAULT NULL COMMENT '统计范围团队（空表示本机构）',
    `period_start` date NOT NULL COMMENT '周期起',
    `period_end` date NOT NULL COMMENT '周期止',
    `rule_version_id` bigint NOT NULL COMMENT '口径规则版本',
    `numerator` int UNSIGNED NOT NULL DEFAULT 0 COMMENT '分子',
    `denominator` int UNSIGNED NOT NULL DEFAULT 0 COMMENT '分母',
    `excluded_json` json DEFAULT NULL COMMENT '单列项计数（无效/取消/转出/失访）',
    `caliber_note` varchar(500) DEFAULT NULL COMMENT '口径说明',
    `status` tinyint UNSIGNED NOT NULL DEFAULT 1 COMMENT '状态（1：草稿；2：已确认；3：已作废）',
    `confirmed_by` bigint DEFAULT NULL COMMENT '确认人',
    `confirmed_time` datetime DEFAULT NULL COMMENT '确认时间',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    `update_user` bigint DEFAULT NULL COMMENT '修改人',
    `update_time` datetime DEFAULT NULL COMMENT '修改时间',
    `deleted` bigint NOT NULL DEFAULT 0 COMMENT '是否已删除（0：否；id：是）',
    PRIMARY KEY (`id`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_metric_period`(`tenant_id`, `metric_code`, `period_start`),
    INDEX `idx_create_user`(`create_user`),
    INDEX `idx_update_user`(`update_user`),
    INDEX `idx_deleted`(`deleted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='统计批次表';

CREATE TABLE IF NOT EXISTS `cd_stat_batch_item` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `batch_id` bigint NOT NULL COMMENT '统计批次ID',
    `subject_type` tinyint UNSIGNED NOT NULL COMMENT '对象类型（1：任务；2：转诊；3：纳管）',
    `subject_id` bigint NOT NULL COMMENT '对象ID',
    `role` tinyint UNSIGNED NOT NULL COMMENT '角色（1：分子；2：分母；3：单列-无效；4：单列-取消；5：单列-转出；6：单列-失访）',
    `reason` varchar(100) DEFAULT NULL COMMENT '说明',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    PRIMARY KEY (`id`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_batch_role`(`batch_id`, `role`),
    INDEX `idx_subject`(`subject_type`, `subject_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='统计批次明细表';

CREATE TABLE IF NOT EXISTS `cd_access_grant` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `user_id` bigint NOT NULL COMMENT '被授权用户',
    `resident_id` bigint DEFAULT NULL COMMENT '居民ID',
    `enrollment_id` bigint DEFAULT NULL COMMENT '纳管ID（可只授权到某病种）',
    `grant_type` tinyint UNSIGNED NOT NULL COMMENT '类型（1：查阅；2：操作；3：交接后保留查阅）',
    `purpose` varchar(100) NOT NULL COMMENT '用途',
    `valid_from` datetime NOT NULL COMMENT '有效期起',
    `valid_to` datetime NOT NULL COMMENT '有效期止',
    `status` tinyint UNSIGNED NOT NULL DEFAULT 1 COMMENT '状态（1：有效；2：已撤销；3：已过期）',
    `approved_by` bigint DEFAULT NULL COMMENT '批准人',
    `revoke_time` datetime DEFAULT NULL COMMENT '撤销时间',
    `revoke_reason` varchar(200) DEFAULT NULL COMMENT '撤销原因',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    `update_user` bigint DEFAULT NULL COMMENT '修改人',
    `update_time` datetime DEFAULT NULL COMMENT '修改时间',
    `deleted` bigint NOT NULL DEFAULT 0 COMMENT '是否已删除（0：否；id：是）',
    PRIMARY KEY (`id`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_user_resident`(`user_id`, `resident_id`, `status`),
    INDEX `idx_create_user`(`create_user`),
    INDEX `idx_update_user`(`update_user`),
    INDEX `idx_deleted`(`deleted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='患者级访问授权表';

CREATE TABLE IF NOT EXISTS `cd_audit_log` (
    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID',
    `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户ID',
    `user_id` bigint NOT NULL COMMENT '操作者',
    `action` tinyint UNSIGNED NOT NULL COMMENT '操作（1：查阅；2：新增；3：修改；4：更正；5：授权变更；6：导出；7：拒绝访问；8：归档提交）',
    `object_type` varchar(30) NOT NULL COMMENT '对象类型',
    `object_id` bigint NOT NULL COMMENT '内部记录标识',
    `resident_id` bigint DEFAULT NULL COMMENT '居民ID',
    `result` tinyint UNSIGNED NOT NULL COMMENT '结果（1：成功；2：拒绝；3：失败）',
    `deny_reason` varchar(30) DEFAULT NULL COMMENT '拒绝原因编码',
    `client_ip` varchar(45) DEFAULT NULL COMMENT '客户端IP',
    `request_id` varchar(64) DEFAULT NULL COMMENT '请求标识',
    `occur_time` datetime NOT NULL COMMENT '发生时间',
    `create_user` bigint NOT NULL COMMENT '创建人',
    `create_time` datetime NOT NULL COMMENT '创建时间',
    PRIMARY KEY (`id`),
    INDEX `idx_tenant_id`(`tenant_id`),
    INDEX `idx_resident_time`(`resident_id`, `occur_time`),
    INDEX `idx_user_time`(`user_id`, `occur_time`),
    INDEX `idx_action_time`(`action`, `occur_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='患者级审计日志表';
```
