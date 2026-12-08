-- liquibase formatted sql

-- changeset chronic:1
-- comment 慢病管理一期表结构（PostgreSQL）

-- ───── A 居民与合规 ─────
CREATE TABLE IF NOT EXISTS "cd_resident" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "archive_no" varchar(64) DEFAULT NULL,
    "name" varchar(50) NOT NULL,
    "gender" int2 NOT NULL DEFAULT 0,
    "birth_date" date NOT NULL,
    "id_card_enc" varchar(256) DEFAULT NULL,
    "id_card_hash" char(64) DEFAULT NULL,
    "phone_enc" varchar(256) DEFAULT NULL,
    "phone_tail" char(4) DEFAULT NULL,
    "address" varchar(200) DEFAULT NULL,
    "source_system" varchar(50) DEFAULT NULL,
    "verify_status" int2 NOT NULL DEFAULT 1,
    "verified_by" int8 DEFAULT NULL,
    "verified_time" timestamp DEFAULT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    "update_user" int8 DEFAULT NULL,
    "update_time" timestamp DEFAULT NULL,
    "deleted" int8 NOT NULL DEFAULT 0,
    PRIMARY KEY ("id")
);
CREATE UNIQUE INDEX IF NOT EXISTS "uk_resident_tenant_archive_no" ON "cd_resident" ("tenant_id", "archive_no", "deleted");
CREATE INDEX IF NOT EXISTS "idx_resident_id_card_hash" ON "cd_resident" ("tenant_id", "id_card_hash");
CREATE INDEX IF NOT EXISTS "idx_resident_name_birth" ON "cd_resident" ("name", "birth_date");
CREATE INDEX IF NOT EXISTS "idx_resident_create_user" ON "cd_resident" ("create_user");
CREATE INDEX IF NOT EXISTS "idx_resident_update_user" ON "cd_resident" ("update_user");
CREATE INDEX IF NOT EXISTS "idx_resident_deleted" ON "cd_resident" ("deleted");
COMMENT ON COLUMN "cd_resident"."id" IS 'ID';
COMMENT ON COLUMN "cd_resident"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_resident"."archive_no" IS '权威档案标识（公卫档案号）';
COMMENT ON COLUMN "cd_resident"."name" IS '姓名';
COMMENT ON COLUMN "cd_resident"."gender" IS '性别（0：未知；1：男；2：女）';
COMMENT ON COLUMN "cd_resident"."birth_date" IS '出生日期';
COMMENT ON COLUMN "cd_resident"."id_card_enc" IS '身份证号（字段加密）';
COMMENT ON COLUMN "cd_resident"."id_card_hash" IS '身份证号匹配摘要（HMAC-SHA256，不可逆）';
COMMENT ON COLUMN "cd_resident"."phone_enc" IS '联系电话（字段加密）';
COMMENT ON COLUMN "cd_resident"."phone_tail" IS '电话尾号（展示与粗匹配）';
COMMENT ON COLUMN "cd_resident"."address" IS '居住地（街道级）';
COMMENT ON COLUMN "cd_resident"."source_system" IS '档案来源系统';
COMMENT ON COLUMN "cd_resident"."verify_status" IS '核验状态（1：待核验；2：已关联；3：身份争议冻结）';
COMMENT ON COLUMN "cd_resident"."verified_by" IS '核验人';
COMMENT ON COLUMN "cd_resident"."verified_time" IS '核验时间';
COMMENT ON COLUMN "cd_resident"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_resident"."create_time" IS '创建时间';
COMMENT ON COLUMN "cd_resident"."update_user" IS '修改人';
COMMENT ON COLUMN "cd_resident"."update_time" IS '修改时间';
COMMENT ON COLUMN "cd_resident"."deleted" IS '是否已删除（0：否；id：是）';
COMMENT ON TABLE "cd_resident" IS '居民主档表';

CREATE TABLE IF NOT EXISTS "cd_resident_contact" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "resident_id" int8 NOT NULL,
    "name" varchar(50) NOT NULL,
    "relation" int2 NOT NULL DEFAULT 4,
    "phone_enc" varchar(256) DEFAULT NULL,
    "is_agent" bool NOT NULL DEFAULT false,
    "agent_scope" varchar(200) DEFAULT NULL,
    "agent_valid_from" date DEFAULT NULL,
    "agent_valid_to" date DEFAULT NULL,
    "evidence_ref" varchar(200) DEFAULT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    "update_user" int8 DEFAULT NULL,
    "update_time" timestamp DEFAULT NULL,
    "deleted" int8 NOT NULL DEFAULT 0,
    PRIMARY KEY ("id")
);
CREATE INDEX IF NOT EXISTS "idx_resident_contact_tenant_id" ON "cd_resident_contact" ("tenant_id");
CREATE INDEX IF NOT EXISTS "idx_resident_contact_resident_id" ON "cd_resident_contact" ("resident_id");
CREATE INDEX IF NOT EXISTS "idx_resident_contact_create_user" ON "cd_resident_contact" ("create_user");
CREATE INDEX IF NOT EXISTS "idx_resident_contact_update_user" ON "cd_resident_contact" ("update_user");
CREATE INDEX IF NOT EXISTS "idx_resident_contact_deleted" ON "cd_resident_contact" ("deleted");
COMMENT ON COLUMN "cd_resident_contact"."id" IS 'ID';
COMMENT ON COLUMN "cd_resident_contact"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_resident_contact"."resident_id" IS '居民ID';
COMMENT ON COLUMN "cd_resident_contact"."name" IS '姓名';
COMMENT ON COLUMN "cd_resident_contact"."relation" IS '关系（1：配偶；2：子女；3：父母；4：其他）';
COMMENT ON COLUMN "cd_resident_contact"."phone_enc" IS '联系电话（字段加密）';
COMMENT ON COLUMN "cd_resident_contact"."is_agent" IS '是否授权代理人';
COMMENT ON COLUMN "cd_resident_contact"."agent_scope" IS '代理范围';
COMMENT ON COLUMN "cd_resident_contact"."agent_valid_from" IS '代理起始日';
COMMENT ON COLUMN "cd_resident_contact"."agent_valid_to" IS '代理截止日';
COMMENT ON COLUMN "cd_resident_contact"."evidence_ref" IS '授权凭证引用';
COMMENT ON COLUMN "cd_resident_contact"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_resident_contact"."create_time" IS '创建时间';
COMMENT ON COLUMN "cd_resident_contact"."update_user" IS '修改人';
COMMENT ON COLUMN "cd_resident_contact"."update_time" IS '修改时间';
COMMENT ON COLUMN "cd_resident_contact"."deleted" IS '是否已删除（0：否；id：是）';
COMMENT ON TABLE "cd_resident_contact" IS '居民联系人/代理人表';

CREATE TABLE IF NOT EXISTS "cd_resident_dup_suspect" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "resident_id_a" int8 NOT NULL,
    "resident_id_b" int8 NOT NULL,
    "match_basis" varchar(200) DEFAULT NULL,
    "status" int2 NOT NULL DEFAULT 1,
    "handled_by" int8 DEFAULT NULL,
    "handled_time" timestamp DEFAULT NULL,
    "handle_remark" varchar(200) DEFAULT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    "update_user" int8 DEFAULT NULL,
    "update_time" timestamp DEFAULT NULL,
    "deleted" int8 NOT NULL DEFAULT 0,
    PRIMARY KEY ("id")
);
CREATE UNIQUE INDEX IF NOT EXISTS "uk_resident_dup_suspect_pair" ON "cd_resident_dup_suspect" ("resident_id_a", "resident_id_b", "deleted");
CREATE INDEX IF NOT EXISTS "idx_resident_dup_suspect_status" ON "cd_resident_dup_suspect" ("tenant_id", "status");
CREATE INDEX IF NOT EXISTS "idx_resident_dup_suspect_resident_b" ON "cd_resident_dup_suspect" ("resident_id_b");
CREATE INDEX IF NOT EXISTS "idx_resident_dup_suspect_create_user" ON "cd_resident_dup_suspect" ("create_user");
CREATE INDEX IF NOT EXISTS "idx_resident_dup_suspect_update_user" ON "cd_resident_dup_suspect" ("update_user");
CREATE INDEX IF NOT EXISTS "idx_resident_dup_suspect_deleted" ON "cd_resident_dup_suspect" ("deleted");
COMMENT ON COLUMN "cd_resident_dup_suspect"."id" IS 'ID';
COMMENT ON COLUMN "cd_resident_dup_suspect"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_resident_dup_suspect"."resident_id_a" IS '居民A';
COMMENT ON COLUMN "cd_resident_dup_suspect"."resident_id_b" IS '居民B';
COMMENT ON COLUMN "cd_resident_dup_suspect"."match_basis" IS '匹配依据（如同名同龄、电话尾号相同）';
COMMENT ON COLUMN "cd_resident_dup_suspect"."status" IS '状态（1：待核验；2：确认不同人；3：确认同一人待合并；4：已人工合并）';
COMMENT ON COLUMN "cd_resident_dup_suspect"."handled_by" IS '核验人';
COMMENT ON COLUMN "cd_resident_dup_suspect"."handled_time" IS '核验时间';
COMMENT ON COLUMN "cd_resident_dup_suspect"."handle_remark" IS '核验说明';
COMMENT ON COLUMN "cd_resident_dup_suspect"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_resident_dup_suspect"."create_time" IS '创建时间';
COMMENT ON COLUMN "cd_resident_dup_suspect"."update_user" IS '修改人';
COMMENT ON COLUMN "cd_resident_dup_suspect"."update_time" IS '修改时间';
COMMENT ON COLUMN "cd_resident_dup_suspect"."deleted" IS '是否已删除（0：否；id：是）';
COMMENT ON TABLE "cd_resident_dup_suspect" IS '疑似重复居民表';

CREATE TABLE IF NOT EXISTS "cd_consent" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "resident_id" int8 NOT NULL,
    "purpose" varchar(100) NOT NULL,
    "legal_basis" int2 NOT NULL,
    "consent_status" int2 NOT NULL DEFAULT 1,
    "consent_time" timestamp DEFAULT NULL,
    "withdraw_time" timestamp DEFAULT NULL,
    "valid_to" date DEFAULT NULL,
    "scope" varchar(500) DEFAULT NULL,
    "evidence_ref" varchar(200) DEFAULT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    "update_user" int8 DEFAULT NULL,
    "update_time" timestamp DEFAULT NULL,
    "deleted" int8 NOT NULL DEFAULT 0,
    PRIMARY KEY ("id")
);
CREATE INDEX IF NOT EXISTS "idx_consent_tenant_id" ON "cd_consent" ("tenant_id");
CREATE INDEX IF NOT EXISTS "idx_consent_resident_purpose" ON "cd_consent" ("resident_id", "purpose");
CREATE INDEX IF NOT EXISTS "idx_consent_create_user" ON "cd_consent" ("create_user");
CREATE INDEX IF NOT EXISTS "idx_consent_update_user" ON "cd_consent" ("update_user");
CREATE INDEX IF NOT EXISTS "idx_consent_deleted" ON "cd_consent" ("deleted");
COMMENT ON COLUMN "cd_consent"."id" IS 'ID';
COMMENT ON COLUMN "cd_consent"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_consent"."resident_id" IS '居民ID';
COMMENT ON COLUMN "cd_consent"."purpose" IS '处理目的';
COMMENT ON COLUMN "cd_consent"."legal_basis" IS '合法依据（1：个人同意；2：法定职责；3：其他法定依据）';
COMMENT ON COLUMN "cd_consent"."consent_status" IS '状态（1：有效；2：已撤回；3：已过期）';
COMMENT ON COLUMN "cd_consent"."consent_time" IS '取得时间';
COMMENT ON COLUMN "cd_consent"."withdraw_time" IS '撤回时间';
COMMENT ON COLUMN "cd_consent"."valid_to" IS '有效期至';
COMMENT ON COLUMN "cd_consent"."scope" IS '字段范围与接收方编码（不含居民信息）';
COMMENT ON COLUMN "cd_consent"."evidence_ref" IS '同意书凭证引用';
COMMENT ON COLUMN "cd_consent"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_consent"."create_time" IS '创建时间';
COMMENT ON COLUMN "cd_consent"."update_user" IS '修改人';
COMMENT ON COLUMN "cd_consent"."update_time" IS '修改时间';
COMMENT ON COLUMN "cd_consent"."deleted" IS '是否已删除（0：否；id：是）';
COMMENT ON TABLE "cd_consent" IS '个人信息处理依据表';

CREATE TABLE IF NOT EXISTS "cd_resident_account" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "resident_id" int8 NOT NULL,
    "contact_id" int8 DEFAULT NULL,
    "bind_role" int2 NOT NULL DEFAULT 1,
    "channel" int2 NOT NULL DEFAULT 1,
    "openid_hash" char(64) DEFAULT NULL,
    "unionid_hash" char(64) DEFAULT NULL,
    "phone_enc" varchar(256) DEFAULT NULL,
    "phone_hash" char(64) DEFAULT NULL,
    "phone_tail" char(4) DEFAULT NULL,
    "verify_status" int2 NOT NULL DEFAULT 1,
    "verified_time" timestamp DEFAULT NULL,
    "unbind_time" timestamp DEFAULT NULL,
    "unbind_reason" varchar(200) DEFAULT NULL,
    "last_login_time" timestamp DEFAULT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    "update_user" int8 DEFAULT NULL,
    "update_time" timestamp DEFAULT NULL,
    "deleted" int8 NOT NULL DEFAULT 0,
    PRIMARY KEY ("id")
);
CREATE UNIQUE INDEX IF NOT EXISTS "uk_resident_account_tenant_channel_openid" ON "cd_resident_account" ("tenant_id", "channel", "openid_hash", "deleted");
CREATE UNIQUE INDEX IF NOT EXISTS "uk_resident_account_tenant_resident_role_phone" ON "cd_resident_account" ("tenant_id", "resident_id", "bind_role", "phone_hash", "deleted");
CREATE INDEX IF NOT EXISTS "idx_resident_account_resident_id" ON "cd_resident_account" ("resident_id");
CREATE INDEX IF NOT EXISTS "idx_resident_account_contact_id" ON "cd_resident_account" ("contact_id");
CREATE INDEX IF NOT EXISTS "idx_resident_account_phone_hash" ON "cd_resident_account" ("tenant_id", "phone_hash");
CREATE INDEX IF NOT EXISTS "idx_resident_account_create_user" ON "cd_resident_account" ("create_user");
CREATE INDEX IF NOT EXISTS "idx_resident_account_update_user" ON "cd_resident_account" ("update_user");
CREATE INDEX IF NOT EXISTS "idx_resident_account_deleted" ON "cd_resident_account" ("deleted");
COMMENT ON COLUMN "cd_resident_account"."id" IS 'ID';
COMMENT ON COLUMN "cd_resident_account"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_resident_account"."resident_id" IS '居民ID';
COMMENT ON COLUMN "cd_resident_account"."contact_id" IS '代理人记录ID（bind_role=2 时关联 cd_resident_contact）';
COMMENT ON COLUMN "cd_resident_account"."bind_role" IS '绑定身份（1：居民本人；2：授权代理人/家属）';
COMMENT ON COLUMN "cd_resident_account"."channel" IS '登录渠道（1：微信小程序；2：手机号验证码；3：App）';
COMMENT ON COLUMN "cd_resident_account"."openid_hash" IS '微信OpenID摘要（HMAC-SHA256，不可逆）';
COMMENT ON COLUMN "cd_resident_account"."unionid_hash" IS '微信UnionID摘要（HMAC-SHA256，不可逆）';
COMMENT ON COLUMN "cd_resident_account"."phone_enc" IS '登录手机号（字段加密）';
COMMENT ON COLUMN "cd_resident_account"."phone_hash" IS '登录手机号匹配摘要（HMAC-SHA256，不可逆）';
COMMENT ON COLUMN "cd_resident_account"."phone_tail" IS '手机号尾号（展示用）';
COMMENT ON COLUMN "cd_resident_account"."verify_status" IS '实名绑定状态（1：待核验；2：已绑定；3：已解绑；4：已冻结）';
COMMENT ON COLUMN "cd_resident_account"."verified_time" IS '绑定核验时间';
COMMENT ON COLUMN "cd_resident_account"."unbind_time" IS '解绑时间';
COMMENT ON COLUMN "cd_resident_account"."unbind_reason" IS '解绑或冻结原因（不含临床详情）';
COMMENT ON COLUMN "cd_resident_account"."last_login_time" IS '最近登录时间';
COMMENT ON COLUMN "cd_resident_account"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_resident_account"."create_time" IS '创建时间';
COMMENT ON COLUMN "cd_resident_account"."update_user" IS '修改人';
COMMENT ON COLUMN "cd_resident_account"."update_time" IS '修改时间';
COMMENT ON COLUMN "cd_resident_account"."deleted" IS '是否已删除（0：否；id：是）';
COMMENT ON TABLE "cd_resident_account" IS '居民端账号绑定表';


-- ───── B 纳管与责任 ─────
CREATE TABLE IF NOT EXISTS "cd_team" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "name" varchar(50) NOT NULL,
    "leader_user_id" int8 DEFAULT NULL,
    "status" int2 NOT NULL DEFAULT 1,
    "description" varchar(200) DEFAULT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    "update_user" int8 DEFAULT NULL,
    "update_time" timestamp DEFAULT NULL,
    "deleted" int8 NOT NULL DEFAULT 0,
    PRIMARY KEY ("id")
);
CREATE UNIQUE INDEX IF NOT EXISTS "uk_team_tenant_name" ON "cd_team" ("tenant_id", "name", "deleted");
CREATE INDEX IF NOT EXISTS "idx_team_create_user" ON "cd_team" ("create_user");
CREATE INDEX IF NOT EXISTS "idx_team_update_user" ON "cd_team" ("update_user");
CREATE INDEX IF NOT EXISTS "idx_team_deleted" ON "cd_team" ("deleted");
COMMENT ON COLUMN "cd_team"."id" IS 'ID';
COMMENT ON COLUMN "cd_team"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_team"."name" IS '团队名称';
COMMENT ON COLUMN "cd_team"."leader_user_id" IS '团队负责人（公卫负责人）';
COMMENT ON COLUMN "cd_team"."status" IS '状态（1：启用；2：禁用）';
COMMENT ON COLUMN "cd_team"."description" IS '描述';
COMMENT ON COLUMN "cd_team"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_team"."create_time" IS '创建时间';
COMMENT ON COLUMN "cd_team"."update_user" IS '修改人';
COMMENT ON COLUMN "cd_team"."update_time" IS '修改时间';
COMMENT ON COLUMN "cd_team"."deleted" IS '是否已删除（0：否；id：是）';
COMMENT ON TABLE "cd_team" IS '随访团队表';

CREATE TABLE IF NOT EXISTS "cd_team_member" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "team_id" int8 NOT NULL,
    "user_id" int8 NOT NULL,
    "member_role" int2 NOT NULL,
    "is_custodian" bool NOT NULL DEFAULT false,
    "join_date" date NOT NULL,
    "leave_date" date DEFAULT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    "update_user" int8 DEFAULT NULL,
    "update_time" timestamp DEFAULT NULL,
    "deleted" int8 NOT NULL DEFAULT 0,
    PRIMARY KEY ("id")
);
CREATE UNIQUE INDEX IF NOT EXISTS "uk_team_member_team_user" ON "cd_team_member" ("team_id", "user_id", "deleted");
CREATE INDEX IF NOT EXISTS "idx_team_member_tenant_id" ON "cd_team_member" ("tenant_id");
CREATE INDEX IF NOT EXISTS "idx_team_member_user_id" ON "cd_team_member" ("user_id");
CREATE INDEX IF NOT EXISTS "idx_team_member_create_user" ON "cd_team_member" ("create_user");
CREATE INDEX IF NOT EXISTS "idx_team_member_update_user" ON "cd_team_member" ("update_user");
CREATE INDEX IF NOT EXISTS "idx_team_member_deleted" ON "cd_team_member" ("deleted");
COMMENT ON COLUMN "cd_team_member"."id" IS 'ID';
COMMENT ON COLUMN "cd_team_member"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_team_member"."team_id" IS '团队ID';
COMMENT ON COLUMN "cd_team_member"."user_id" IS '用户ID';
COMMENT ON COLUMN "cd_team_member"."member_role" IS '成员角色（1：家庭医生；2：护士；3：公卫负责人；4：随访成员）';
COMMENT ON COLUMN "cd_team_member"."is_custodian" IS '是否具备代管资格';
COMMENT ON COLUMN "cd_team_member"."join_date" IS '加入日期';
COMMENT ON COLUMN "cd_team_member"."leave_date" IS '离开日期';
COMMENT ON COLUMN "cd_team_member"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_team_member"."create_time" IS '创建时间';
COMMENT ON COLUMN "cd_team_member"."update_user" IS '修改人';
COMMENT ON COLUMN "cd_team_member"."update_time" IS '修改时间';
COMMENT ON COLUMN "cd_team_member"."deleted" IS '是否已删除（0：否；id：是）';
COMMENT ON TABLE "cd_team_member" IS '团队成员表';

CREATE TABLE IF NOT EXISTS "cd_enrollment" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "resident_id" int8 NOT NULL,
    "disease_type" int2 NOT NULL,
    "cycle_no" int4 NOT NULL DEFAULT 1,
    "status" int2 NOT NULL DEFAULT 1,
    "team_id" int8 DEFAULT NULL,
    "owner_user_id" int8 DEFAULT NULL,
    "custodian_user_id" int8 DEFAULT NULL,
    "diagnosis_evidence_ref" varchar(200) DEFAULT NULL,
    "diagnosis_date" date DEFAULT NULL,
    "source" int2 NOT NULL DEFAULT 2,
    "service_org_name" varchar(100) DEFAULT NULL,
    "archive_mode" int2 NOT NULL DEFAULT 2,
    "risk_grade" int2 DEFAULT NULL,
    "rule_version_id" int8 DEFAULT NULL,
    "start_date" date DEFAULT NULL,
    "end_date" date DEFAULT NULL,
    "exit_reason" int2 DEFAULT NULL,
    "lost_status" int2 NOT NULL DEFAULT 0,
    "lost_time" timestamp DEFAULT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    "update_user" int8 DEFAULT NULL,
    "update_time" timestamp DEFAULT NULL,
    "deleted" int8 NOT NULL DEFAULT 0,
    PRIMARY KEY ("id")
);
CREATE UNIQUE INDEX IF NOT EXISTS "uk_enrollment_resident_disease_cycle" ON "cd_enrollment" ("resident_id", "disease_type", "cycle_no", "deleted");
CREATE INDEX IF NOT EXISTS "idx_enrollment_tenant_id" ON "cd_enrollment" ("tenant_id");
CREATE INDEX IF NOT EXISTS "idx_enrollment_team_status" ON "cd_enrollment" ("team_id", "status");
CREATE INDEX IF NOT EXISTS "idx_enrollment_owner_status" ON "cd_enrollment" ("owner_user_id", "status");
CREATE INDEX IF NOT EXISTS "idx_enrollment_create_user" ON "cd_enrollment" ("create_user");
CREATE INDEX IF NOT EXISTS "idx_enrollment_update_user" ON "cd_enrollment" ("update_user");
CREATE INDEX IF NOT EXISTS "idx_enrollment_deleted" ON "cd_enrollment" ("deleted");
COMMENT ON COLUMN "cd_enrollment"."id" IS 'ID';
COMMENT ON COLUMN "cd_enrollment"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_enrollment"."resident_id" IS '居民ID';
COMMENT ON COLUMN "cd_enrollment"."disease_type" IS '病种（1：原发性高血压；2：2型糖尿病）';
COMMENT ON COLUMN "cd_enrollment"."cycle_no" IS '纳管轮次（复纳递增）';
COMMENT ON COLUMN "cd_enrollment"."status" IS '状态（1：待核验；2：在管；3：暂停；4：转出；5：退出）';
COMMENT ON COLUMN "cd_enrollment"."team_id" IS '归属团队';
COMMENT ON COLUMN "cd_enrollment"."owner_user_id" IS '责任人';
COMMENT ON COLUMN "cd_enrollment"."custodian_user_id" IS '代管人';
COMMENT ON COLUMN "cd_enrollment"."diagnosis_evidence_ref" IS '确诊依据引用';
COMMENT ON COLUMN "cd_enrollment"."diagnosis_date" IS '确诊日期';
COMMENT ON COLUMN "cd_enrollment"."source" IS '来源（1：名册导入；2：新建核验；3：转入）';
COMMENT ON COLUMN "cd_enrollment"."service_org_name" IS '服务机构';
COMMENT ON COLUMN "cd_enrollment"."archive_mode" IS '归档模式（1：授权写回；2：仅任务追踪）';
COMMENT ON COLUMN "cd_enrollment"."risk_grade" IS '分级（1：绿；2：黄；3：红），规则由机构确认';
COMMENT ON COLUMN "cd_enrollment"."rule_version_id" IS '适用规则版本';
COMMENT ON COLUMN "cd_enrollment"."start_date" IS '纳管起始日';
COMMENT ON COLUMN "cd_enrollment"."end_date" IS '纳管结束日';
COMMENT ON COLUMN "cd_enrollment"."exit_reason" IS '转出/退出原因（1：死亡；2：迁出；3：失访；4：拒绝管理；5：确诊排除；6：其他）';
COMMENT ON COLUMN "cd_enrollment"."lost_status" IS '失访状态（0：未失访；1：疑似失访；2：已认定失访）；认定须授权人员确认，不凭多次未接通自动认定';
COMMENT ON COLUMN "cd_enrollment"."lost_time" IS '失访认定时间';
COMMENT ON COLUMN "cd_enrollment"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_enrollment"."create_time" IS '创建时间';
COMMENT ON COLUMN "cd_enrollment"."update_user" IS '修改人';
COMMENT ON COLUMN "cd_enrollment"."update_time" IS '修改时间';
COMMENT ON COLUMN "cd_enrollment"."deleted" IS '是否已删除（0：否；id：是）';
COMMENT ON TABLE "cd_enrollment" IS '病种纳管关系表';

CREATE TABLE IF NOT EXISTS "cd_enrollment_event" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "enrollment_id" int8 NOT NULL,
    "event_type" int2 NOT NULL,
    "from_status" int2 DEFAULT NULL,
    "to_status" int2 DEFAULT NULL,
    "effective_time" timestamp NOT NULL,
    "reason_code" int2 DEFAULT NULL,
    "reason" varchar(200) DEFAULT NULL,
    "source" int2 NOT NULL,
    "evidence_ref" varchar(200) DEFAULT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    PRIMARY KEY ("id")
);
CREATE INDEX IF NOT EXISTS "idx_enrollment_event_tenant_id" ON "cd_enrollment_event" ("tenant_id");
CREATE INDEX IF NOT EXISTS "idx_enrollment_event_enrollment_time" ON "cd_enrollment_event" ("enrollment_id", "effective_time");
COMMENT ON COLUMN "cd_enrollment_event"."id" IS 'ID';
COMMENT ON COLUMN "cd_enrollment_event"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_enrollment_event"."enrollment_id" IS '纳管ID';
COMMENT ON COLUMN "cd_enrollment_event"."event_type" IS '事件（1：启动；2：暂停；3：恢复；4：转入；5：转出；6：退出；7：责任变更；8：分级调整；9：失访认定；10：失访解除）';
COMMENT ON COLUMN "cd_enrollment_event"."from_status" IS '原纳管状态（1：待核验；2：在管；3：暂停；4：转出；5：退出）';
COMMENT ON COLUMN "cd_enrollment_event"."to_status" IS '新纳管状态（取值同原纳管状态）';
COMMENT ON COLUMN "cd_enrollment_event"."effective_time" IS '业务生效时间';
COMMENT ON COLUMN "cd_enrollment_event"."reason_code" IS '原因编码（取值同 cd_enrollment.exit_reason）';
COMMENT ON COLUMN "cd_enrollment_event"."reason" IS '原因说明（不含临床详情）';
COMMENT ON COLUMN "cd_enrollment_event"."source" IS '来源（1：正式名册；2：凭证；3：人工核实）';
COMMENT ON COLUMN "cd_enrollment_event"."evidence_ref" IS '证据引用';
COMMENT ON COLUMN "cd_enrollment_event"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_enrollment_event"."create_time" IS '创建时间';
COMMENT ON TABLE "cd_enrollment_event" IS '纳管事件历史表';

CREATE TABLE IF NOT EXISTS "cd_handover" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "enrollment_id" int8 NOT NULL,
    "object_type" int2 NOT NULL DEFAULT 1,
    "object_id" int8 DEFAULT NULL,
    "handover_type" int2 NOT NULL,
    "from_user_id" int8 NOT NULL,
    "to_user_id" int8 NOT NULL,
    "status" int2 NOT NULL DEFAULT 1,
    "reason" varchar(200) DEFAULT NULL,
    "submit_time" timestamp NOT NULL,
    "confirm_time" timestamp DEFAULT NULL,
    "escalated_to" int8 DEFAULT NULL,
    "end_time" timestamp DEFAULT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    "update_user" int8 DEFAULT NULL,
    "update_time" timestamp DEFAULT NULL,
    "deleted" int8 NOT NULL DEFAULT 0,
    PRIMARY KEY ("id")
);
CREATE INDEX IF NOT EXISTS "idx_handover_tenant_id" ON "cd_handover" ("tenant_id");
CREATE INDEX IF NOT EXISTS "idx_handover_to_status" ON "cd_handover" ("to_user_id", "status");
CREATE INDEX IF NOT EXISTS "idx_handover_enrollment_id" ON "cd_handover" ("enrollment_id");
CREATE INDEX IF NOT EXISTS "idx_handover_object" ON "cd_handover" ("object_type", "object_id");
CREATE INDEX IF NOT EXISTS "idx_handover_create_user" ON "cd_handover" ("create_user");
CREATE INDEX IF NOT EXISTS "idx_handover_update_user" ON "cd_handover" ("update_user");
CREATE INDEX IF NOT EXISTS "idx_handover_deleted" ON "cd_handover" ("deleted");
COMMENT ON COLUMN "cd_handover"."id" IS 'ID';
COMMENT ON COLUMN "cd_handover"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_handover"."enrollment_id" IS '纳管ID';
COMMENT ON COLUMN "cd_handover"."object_type" IS '交接对象（1：纳管整体含全部未完成事项；2：任务；3：异常；4：转诊）';
COMMENT ON COLUMN "cd_handover"."object_id" IS '对象ID（object_type=1 时为空）';
COMMENT ON COLUMN "cd_handover"."handover_type" IS '类型（1：转派；2：代管）';
COMMENT ON COLUMN "cd_handover"."from_user_id" IS '原经办人';
COMMENT ON COLUMN "cd_handover"."to_user_id" IS '接收人';
COMMENT ON COLUMN "cd_handover"."status" IS '状态（1：待签收；2：已签收；3：已拒绝；4：已撤回；5：超时升级）';
COMMENT ON COLUMN "cd_handover"."reason" IS '交接原因';
COMMENT ON COLUMN "cd_handover"."submit_time" IS '发起时间';
COMMENT ON COLUMN "cd_handover"."confirm_time" IS '签收时间';
COMMENT ON COLUMN "cd_handover"."escalated_to" IS '升级接手人（公卫负责人）';
COMMENT ON COLUMN "cd_handover"."end_time" IS '代管结束时间';
COMMENT ON COLUMN "cd_handover"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_handover"."create_time" IS '创建时间';
COMMENT ON COLUMN "cd_handover"."update_user" IS '修改人';
COMMENT ON COLUMN "cd_handover"."update_time" IS '修改时间';
COMMENT ON COLUMN "cd_handover"."deleted" IS '是否已删除（0：否；id：是）';
COMMENT ON TABLE "cd_handover" IS '责任交接表';


-- ───── C 任务与规则 ─────
CREATE TABLE IF NOT EXISTS "cd_rule_version" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "disease_type" int2 NOT NULL,
    "version_no" varchar(30) NOT NULL,
    "rule_name" varchar(100) NOT NULL,
    "source_type" int2 NOT NULL,
    "region_code" varchar(12) DEFAULT NULL,
    "rule_content" jsonb NOT NULL,
    "effective_from" date NOT NULL,
    "effective_to" date DEFAULT NULL,
    "status" int2 NOT NULL DEFAULT 1,
    "approved_by" int8 DEFAULT NULL,
    "approved_time" timestamp DEFAULT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    "update_user" int8 DEFAULT NULL,
    "update_time" timestamp DEFAULT NULL,
    "deleted" int8 NOT NULL DEFAULT 0,
    PRIMARY KEY ("id")
);
CREATE UNIQUE INDEX IF NOT EXISTS "uk_rule_version_disease_version" ON "cd_rule_version" ("tenant_id", "disease_type", "version_no", "deleted");
CREATE INDEX IF NOT EXISTS "idx_rule_version_create_user" ON "cd_rule_version" ("create_user");
CREATE INDEX IF NOT EXISTS "idx_rule_version_update_user" ON "cd_rule_version" ("update_user");
CREATE INDEX IF NOT EXISTS "idx_rule_version_deleted" ON "cd_rule_version" ("deleted");
COMMENT ON COLUMN "cd_rule_version"."id" IS 'ID';
COMMENT ON COLUMN "cd_rule_version"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_rule_version"."disease_type" IS '病种（1：原发性高血压；2：2型糖尿病）';
COMMENT ON COLUMN "cd_rule_version"."version_no" IS '版本号';
COMMENT ON COLUMN "cd_rule_version"."rule_name" IS '规则名称';
COMMENT ON COLUMN "cd_rule_version"."source_type" IS '来源（1：国家基线；2：地方规则；3：机构确认）';
COMMENT ON COLUMN "cd_rule_version"."region_code" IS '适用地区编码';
COMMENT ON COLUMN "cd_rule_version"."rule_content" IS '规则内容（频次、分级、阈值、计时起点、有效性条件）';
COMMENT ON COLUMN "cd_rule_version"."effective_from" IS '生效日';
COMMENT ON COLUMN "cd_rule_version"."effective_to" IS '失效日';
COMMENT ON COLUMN "cd_rule_version"."status" IS '状态（1：草稿；2：生效；3：禁用）';
COMMENT ON COLUMN "cd_rule_version"."approved_by" IS '确认人';
COMMENT ON COLUMN "cd_rule_version"."approved_time" IS '确认时间';
COMMENT ON COLUMN "cd_rule_version"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_rule_version"."create_time" IS '创建时间';
COMMENT ON COLUMN "cd_rule_version"."update_user" IS '修改人';
COMMENT ON COLUMN "cd_rule_version"."update_time" IS '修改时间';
COMMENT ON COLUMN "cd_rule_version"."deleted" IS '是否已删除（0：否；id：是）';
COMMENT ON TABLE "cd_rule_version" IS '规则版本表';

CREATE TABLE IF NOT EXISTS "cd_task" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "enrollment_id" int8 NOT NULL,
    "resident_id" int8 NOT NULL,
    "disease_type" int2 NOT NULL,
    "task_type" int2 NOT NULL,
    "plan_key" varchar(64) NOT NULL,
    "original_due_date" date NOT NULL,
    "current_due_date" date NOT NULL,
    "status" int2 NOT NULL DEFAULT 1,
    "owner_user_id" int8 DEFAULT NULL,
    "custodian_user_id" int8 DEFAULT NULL,
    "source_ref_type" int2 DEFAULT NULL,
    "source_ref_id" int8 DEFAULT NULL,
    "completed_time" timestamp DEFAULT NULL,
    "cancel_reason" varchar(200) DEFAULT NULL,
    "rule_version_id" int8 DEFAULT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    "update_user" int8 DEFAULT NULL,
    "update_time" timestamp DEFAULT NULL,
    "deleted" int8 NOT NULL DEFAULT 0,
    PRIMARY KEY ("id")
);
CREATE UNIQUE INDEX IF NOT EXISTS "uk_task_enrollment_type_plan" ON "cd_task" ("enrollment_id", "task_type", "plan_key", "deleted");
CREATE INDEX IF NOT EXISTS "idx_task_owner_status_due" ON "cd_task" ("owner_user_id", "status", "current_due_date");
CREATE INDEX IF NOT EXISTS "idx_task_tenant_status_due" ON "cd_task" ("tenant_id", "status", "current_due_date");
CREATE INDEX IF NOT EXISTS "idx_task_resident_id" ON "cd_task" ("resident_id");
CREATE INDEX IF NOT EXISTS "idx_task_create_user" ON "cd_task" ("create_user");
CREATE INDEX IF NOT EXISTS "idx_task_update_user" ON "cd_task" ("update_user");
CREATE INDEX IF NOT EXISTS "idx_task_deleted" ON "cd_task" ("deleted");
COMMENT ON COLUMN "cd_task"."id" IS 'ID';
COMMENT ON COLUMN "cd_task"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_task"."enrollment_id" IS '纳管ID';
COMMENT ON COLUMN "cd_task"."resident_id" IS '居民ID（冗余便于查询）';
COMMENT ON COLUMN "cd_task"."disease_type" IS '病种（冗余）';
COMMENT ON COLUMN "cd_task"."task_type" IS '类型（1：常规随访；2：年度体检；3：血糖检测；4：异常复访；5：转诊追踪；6：归档核对；7：纳管核验）';
COMMENT ON COLUMN "cd_task"."plan_key" IS '计划实例键（如 2027-Q1；异常/转诊类为对应ID），防重复生成';
COMMENT ON COLUMN "cd_task"."original_due_date" IS '原到期日（不可覆盖）';
COMMENT ON COLUMN "cd_task"."current_due_date" IS '当前到期日（改约后）';
COMMENT ON COLUMN "cd_task"."status" IS '状态（1：待分派；2：待处理；3：跟进中；4：已完成；5：已取消）';
COMMENT ON COLUMN "cd_task"."owner_user_id" IS '责任人';
COMMENT ON COLUMN "cd_task"."custodian_user_id" IS '代管人';
COMMENT ON COLUMN "cd_task"."source_ref_type" IS '来源对象类型（1：异常；2：转诊；3：服务记录；4：归档），多态引用不建外键';
COMMENT ON COLUMN "cd_task"."source_ref_id" IS '来源ID';
COMMENT ON COLUMN "cd_task"."completed_time" IS '服务发生时间（按事实，非点击时间）';
COMMENT ON COLUMN "cd_task"."cancel_reason" IS '取消原因';
COMMENT ON COLUMN "cd_task"."rule_version_id" IS '生成所用规则版本';
COMMENT ON COLUMN "cd_task"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_task"."create_time" IS '创建时间';
COMMENT ON COLUMN "cd_task"."update_user" IS '修改人';
COMMENT ON COLUMN "cd_task"."update_time" IS '修改时间';
COMMENT ON COLUMN "cd_task"."deleted" IS '是否已删除（0：否；id：是）';
COMMENT ON TABLE "cd_task" IS '随访任务表';

CREATE TABLE IF NOT EXISTS "cd_task_log" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "task_id" int8 NOT NULL,
    "action" int2 NOT NULL,
    "contact_result" int2 DEFAULT NULL,
    "from_due_date" date DEFAULT NULL,
    "to_due_date" date DEFAULT NULL,
    "from_user_id" int8 DEFAULT NULL,
    "to_user_id" int8 DEFAULT NULL,
    "reason" varchar(200) DEFAULT NULL,
    "occur_time" timestamp NOT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    PRIMARY KEY ("id")
);
CREATE INDEX IF NOT EXISTS "idx_task_log_tenant_id" ON "cd_task_log" ("tenant_id");
CREATE INDEX IF NOT EXISTS "idx_task_log_task_time" ON "cd_task_log" ("task_id", "occur_time");
COMMENT ON COLUMN "cd_task_log"."id" IS 'ID';
COMMENT ON COLUMN "cd_task_log"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_task_log"."task_id" IS '任务ID';
COMMENT ON COLUMN "cd_task_log"."action" IS '动作（1：生成；2：分派；3：转派；4：改约；5：联系尝试；6：完成；7：取消；8：重开；9：升级）';
COMMENT ON COLUMN "cd_task_log"."contact_result" IS '联系结果（1：未接通；2：拒访；3：改约；4：爽约；5：迁出；6：死亡）';
COMMENT ON COLUMN "cd_task_log"."from_due_date" IS '改约前到期日';
COMMENT ON COLUMN "cd_task_log"."to_due_date" IS '改约后到期日';
COMMENT ON COLUMN "cd_task_log"."from_user_id" IS '原责任人';
COMMENT ON COLUMN "cd_task_log"."to_user_id" IS '新责任人';
COMMENT ON COLUMN "cd_task_log"."reason" IS '原因（不含临床详情）';
COMMENT ON COLUMN "cd_task_log"."occur_time" IS '业务发生时间';
COMMENT ON COLUMN "cd_task_log"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_task_log"."create_time" IS '创建时间';
COMMENT ON TABLE "cd_task_log" IS '任务动作历史表';


-- ───── D 服务记录与归档 ─────
CREATE TABLE IF NOT EXISTS "cd_service_record" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "resident_id" int8 NOT NULL,
    "task_id" int8 DEFAULT NULL,
    "contact_mode" int2 NOT NULL,
    "service_time" timestamp NOT NULL,
    "place" varchar(100) DEFAULT NULL,
    "executor_user_id" int8 NOT NULL,
    "record_status" int2 NOT NULL DEFAULT 1,
    "confirmed_by" int8 DEFAULT NULL,
    "confirmed_time" timestamp DEFAULT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    "update_user" int8 DEFAULT NULL,
    "update_time" timestamp DEFAULT NULL,
    "deleted" int8 NOT NULL DEFAULT 0,
    PRIMARY KEY ("id")
);
CREATE INDEX IF NOT EXISTS "idx_service_record_tenant_id" ON "cd_service_record" ("tenant_id");
CREATE INDEX IF NOT EXISTS "idx_service_record_resident_time" ON "cd_service_record" ("resident_id", "service_time");
CREATE INDEX IF NOT EXISTS "idx_service_record_task_id" ON "cd_service_record" ("task_id");
CREATE INDEX IF NOT EXISTS "idx_service_record_create_user" ON "cd_service_record" ("create_user");
CREATE INDEX IF NOT EXISTS "idx_service_record_update_user" ON "cd_service_record" ("update_user");
CREATE INDEX IF NOT EXISTS "idx_service_record_deleted" ON "cd_service_record" ("deleted");
COMMENT ON COLUMN "cd_service_record"."id" IS 'ID';
COMMENT ON COLUMN "cd_service_record"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_service_record"."resident_id" IS '居民ID';
COMMENT ON COLUMN "cd_service_record"."task_id" IS '关联任务';
COMMENT ON COLUMN "cd_service_record"."contact_mode" IS '方式（1：面对面；2：电话；3：上门；4：线上；5：门诊）';
COMMENT ON COLUMN "cd_service_record"."service_time" IS '服务发生时间';
COMMENT ON COLUMN "cd_service_record"."place" IS '地点';
COMMENT ON COLUMN "cd_service_record"."executor_user_id" IS '执行人';
COMMENT ON COLUMN "cd_service_record"."record_status" IS '状态（1：草稿；2：已确认服务）';
COMMENT ON COLUMN "cd_service_record"."confirmed_by" IS '确认人（有资质人员）';
COMMENT ON COLUMN "cd_service_record"."confirmed_time" IS '确认时间';
COMMENT ON COLUMN "cd_service_record"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_service_record"."create_time" IS '创建时间';
COMMENT ON COLUMN "cd_service_record"."update_user" IS '修改人';
COMMENT ON COLUMN "cd_service_record"."update_time" IS '修改时间';
COMMENT ON COLUMN "cd_service_record"."deleted" IS '是否已删除（0：否；id：是）';
COMMENT ON TABLE "cd_service_record" IS '服务接触表';

CREATE TABLE IF NOT EXISTS "cd_service_item" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "record_id" int8 NOT NULL,
    "enrollment_id" int8 NOT NULL,
    "disease_type" int2 NOT NULL,
    "service_type" int2 NOT NULL,
    "form_mode" int2 NOT NULL,
    "item_status" int2 NOT NULL DEFAULT 1,
    "result_code" int2 NOT NULL DEFAULT 2,
    "missing_fields" varchar(500) DEFAULT NULL,
    "conclusion_code" int2 DEFAULT NULL,
    "form_data" jsonb DEFAULT NULL,
    "next_follow_date" date DEFAULT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    "update_user" int8 DEFAULT NULL,
    "update_time" timestamp DEFAULT NULL,
    "deleted" int8 NOT NULL DEFAULT 0,
    PRIMARY KEY ("id")
);
CREATE UNIQUE INDEX IF NOT EXISTS "uk_service_item_record_disease_service" ON "cd_service_item" ("record_id", "disease_type", "service_type", "deleted");
CREATE INDEX IF NOT EXISTS "idx_service_item_tenant_id" ON "cd_service_item" ("tenant_id");
CREATE INDEX IF NOT EXISTS "idx_service_item_enrollment_id" ON "cd_service_item" ("enrollment_id");
CREATE INDEX IF NOT EXISTS "idx_service_item_create_user" ON "cd_service_item" ("create_user");
CREATE INDEX IF NOT EXISTS "idx_service_item_update_user" ON "cd_service_item" ("update_user");
CREATE INDEX IF NOT EXISTS "idx_service_item_deleted" ON "cd_service_item" ("deleted");
COMMENT ON COLUMN "cd_service_item"."id" IS 'ID';
COMMENT ON COLUMN "cd_service_item"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_service_item"."record_id" IS '服务接触ID';
COMMENT ON COLUMN "cd_service_item"."enrollment_id" IS '纳管ID';
COMMENT ON COLUMN "cd_service_item"."disease_type" IS '病种（冗余）';
COMMENT ON COLUMN "cd_service_item"."service_type" IS '服务类型（1：随访；2：年度体检；3：血糖检测）';
COMMENT ON COLUMN "cd_service_item"."form_mode" IS '表单模式（1：写回完整表单；2：仅登记结果）';
COMMENT ON COLUMN "cd_service_item"."item_status" IS '状态（1：草稿；2：已确认；3：已作废）';
COMMENT ON COLUMN "cd_service_item"."result_code" IS '结果（1：满足完整性；2：待补全；3：已登记待核验）';
COMMENT ON COLUMN "cd_service_item"."missing_fields" IS '缺项清单（字段编码）';
COMMENT ON COLUMN "cd_service_item"."conclusion_code" IS '结论（1：控制满意；2：控制不满意；3：发现异常）';
COMMENT ON COLUMN "cd_service_item"."form_data" IS '规范表单内容（仅写回模式；不用于追踪模式）';
COMMENT ON COLUMN "cd_service_item"."next_follow_date" IS '下次随访日期';
COMMENT ON COLUMN "cd_service_item"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_service_item"."create_time" IS '创建时间';
COMMENT ON COLUMN "cd_service_item"."update_user" IS '修改人';
COMMENT ON COLUMN "cd_service_item"."update_time" IS '修改时间';
COMMENT ON COLUMN "cd_service_item"."deleted" IS '是否已删除（0：否；id：是）';
COMMENT ON TABLE "cd_service_item" IS '分病种服务记录表';

CREATE TABLE IF NOT EXISTS "cd_service_measure" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "item_id" int8 NOT NULL,
    "measure_code" varchar(30) NOT NULL,
    "value_state" int2 NOT NULL DEFAULT 1,
    "value_num" numeric(8,2) DEFAULT NULL,
    "unit" varchar(10) DEFAULT NULL,
    "source" int2 NOT NULL DEFAULT 1,
    "measured_time" timestamp DEFAULT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    "update_user" int8 DEFAULT NULL,
    "update_time" timestamp DEFAULT NULL,
    "deleted" int8 NOT NULL DEFAULT 0,
    PRIMARY KEY ("id")
);
CREATE UNIQUE INDEX IF NOT EXISTS "uk_service_measure_item_measure" ON "cd_service_measure" ("item_id", "measure_code", "deleted");
CREATE INDEX IF NOT EXISTS "idx_service_measure_tenant_id" ON "cd_service_measure" ("tenant_id");
CREATE INDEX IF NOT EXISTS "idx_service_measure_create_user" ON "cd_service_measure" ("create_user");
CREATE INDEX IF NOT EXISTS "idx_service_measure_update_user" ON "cd_service_measure" ("update_user");
CREATE INDEX IF NOT EXISTS "idx_service_measure_deleted" ON "cd_service_measure" ("deleted");
COMMENT ON COLUMN "cd_service_measure"."id" IS 'ID';
COMMENT ON COLUMN "cd_service_measure"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_service_measure"."item_id" IS '分病种服务记录ID';
COMMENT ON COLUMN "cd_service_measure"."measure_code" IS '指标编码（SBP/DBP/FBG/WEIGHT/WAIST/HR…）';
COMMENT ON COLUMN "cd_service_measure"."value_state" IS '取值状态（1：已测量；2：缺测；3：无法获取；4：未询问）';
COMMENT ON COLUMN "cd_service_measure"."value_num" IS '数值（仅已测量时有值）';
COMMENT ON COLUMN "cd_service_measure"."unit" IS '单位';
COMMENT ON COLUMN "cd_service_measure"."source" IS '来源（1：现场测量；2：居民自报；3：设备）';
COMMENT ON COLUMN "cd_service_measure"."measured_time" IS '测量时间';
COMMENT ON COLUMN "cd_service_measure"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_service_measure"."create_time" IS '创建时间';
COMMENT ON COLUMN "cd_service_measure"."update_user" IS '修改人';
COMMENT ON COLUMN "cd_service_measure"."update_time" IS '修改时间';
COMMENT ON COLUMN "cd_service_measure"."deleted" IS '是否已删除（0：否；id：是）';
COMMENT ON TABLE "cd_service_measure" IS '服务指标表';

CREATE TABLE IF NOT EXISTS "cd_archive_record" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "item_id" int8 NOT NULL,
    "enrollment_id" int8 NOT NULL,
    "version_no" int4 NOT NULL DEFAULT 1,
    "current_flag" int2 DEFAULT NULL,
    "archive_mode" int2 NOT NULL,
    "target_system" varchar(50) DEFAULT NULL,
    "status" int2 NOT NULL DEFAULT 1,
    "receipt_ref" varchar(100) DEFAULT NULL,
    "submit_time" timestamp DEFAULT NULL,
    "confirm_time" timestamp DEFAULT NULL,
    "confirm_by" int8 DEFAULT NULL,
    "reject_reason" varchar(200) DEFAULT NULL,
    "supersedes_id" int8 DEFAULT NULL,
    "correction_reason" varchar(200) DEFAULT NULL,
    "owner_user_id" int8 DEFAULT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    "update_user" int8 DEFAULT NULL,
    "update_time" timestamp DEFAULT NULL,
    "deleted" int8 NOT NULL DEFAULT 0,
    PRIMARY KEY ("id")
);
CREATE UNIQUE INDEX IF NOT EXISTS "uk_archive_record_item_version" ON "cd_archive_record" ("item_id", "version_no", "deleted");
CREATE UNIQUE INDEX IF NOT EXISTS "uk_archive_record_item_current" ON "cd_archive_record" ("item_id", "current_flag", "deleted");
CREATE INDEX IF NOT EXISTS "idx_archive_record_status_owner" ON "cd_archive_record" ("tenant_id", "status", "owner_user_id");
CREATE INDEX IF NOT EXISTS "idx_archive_record_enrollment_id" ON "cd_archive_record" ("enrollment_id");
CREATE INDEX IF NOT EXISTS "idx_archive_record_create_user" ON "cd_archive_record" ("create_user");
CREATE INDEX IF NOT EXISTS "idx_archive_record_update_user" ON "cd_archive_record" ("update_user");
CREATE INDEX IF NOT EXISTS "idx_archive_record_deleted" ON "cd_archive_record" ("deleted");
COMMENT ON COLUMN "cd_archive_record"."id" IS 'ID';
COMMENT ON COLUMN "cd_archive_record"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_archive_record"."item_id" IS '分病种服务记录ID';
COMMENT ON COLUMN "cd_archive_record"."enrollment_id" IS '纳管ID';
COMMENT ON COLUMN "cd_archive_record"."version_no" IS '版本号（更正递增）';
COMMENT ON COLUMN "cd_archive_record"."current_flag" IS '当前有效版本标记（1：当前；空：历史版本），配合唯一键保证每条记录只有一个当前版本';
COMMENT ON COLUMN "cd_archive_record"."archive_mode" IS '归档模式（1：授权写回；2：仅任务追踪）';
COMMENT ON COLUMN "cd_archive_record"."target_system" IS '正式档案系统';
COMMENT ON COLUMN "cd_archive_record"."status" IS '状态（1：未提交；2：待确认；3：已归档；4：已拒绝；5：结果未知；6：待核验）';
COMMENT ON COLUMN "cd_archive_record"."receipt_ref" IS '受理号/凭证引用';
COMMENT ON COLUMN "cd_archive_record"."submit_time" IS '提交时间';
COMMENT ON COLUMN "cd_archive_record"."confirm_time" IS '确认时间';
COMMENT ON COLUMN "cd_archive_record"."confirm_by" IS '确认人';
COMMENT ON COLUMN "cd_archive_record"."reject_reason" IS '拒绝原因';
COMMENT ON COLUMN "cd_archive_record"."supersedes_id" IS '被更正的旧版本';
COMMENT ON COLUMN "cd_archive_record"."correction_reason" IS '更正原因';
COMMENT ON COLUMN "cd_archive_record"."owner_user_id" IS '核对责任人';
COMMENT ON COLUMN "cd_archive_record"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_archive_record"."create_time" IS '创建时间';
COMMENT ON COLUMN "cd_archive_record"."update_user" IS '修改人';
COMMENT ON COLUMN "cd_archive_record"."update_time" IS '修改时间';
COMMENT ON COLUMN "cd_archive_record"."deleted" IS '是否已删除（0：否；id：是）';
COMMENT ON TABLE "cd_archive_record" IS '归档状态表';

CREATE TABLE IF NOT EXISTS "cd_archive_log" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "archive_id" int8 NOT NULL,
    "action" int2 NOT NULL,
    "result" int2 NOT NULL,
    "receipt_ref" varchar(100) DEFAULT NULL,
    "reason" varchar(200) DEFAULT NULL,
    "occur_time" timestamp NOT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    PRIMARY KEY ("id")
);
CREATE INDEX IF NOT EXISTS "idx_archive_log_tenant_id" ON "cd_archive_log" ("tenant_id");
CREATE INDEX IF NOT EXISTS "idx_archive_log_archive_time" ON "cd_archive_log" ("archive_id", "occur_time");
COMMENT ON COLUMN "cd_archive_log"."id" IS 'ID';
COMMENT ON COLUMN "cd_archive_log"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_archive_log"."archive_id" IS '归档ID';
COMMENT ON COLUMN "cd_archive_log"."action" IS '动作（1：提交；2：对账；3：人工核查；4：重试；5：补录确认；6：更正；7：凭证关联）';
COMMENT ON COLUMN "cd_archive_log"."result" IS '结果（1：成功；2：失败；3：未知）';
COMMENT ON COLUMN "cd_archive_log"."receipt_ref" IS '受理号/凭证引用';
COMMENT ON COLUMN "cd_archive_log"."reason" IS '说明（不含临床详情）';
COMMENT ON COLUMN "cd_archive_log"."occur_time" IS '发生时间';
COMMENT ON COLUMN "cd_archive_log"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_archive_log"."create_time" IS '创建时间';
COMMENT ON TABLE "cd_archive_log" IS '归档核对历史表';


-- ───── E 异常与转诊 ─────
CREATE TABLE IF NOT EXISTS "cd_abnormal" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "enrollment_id" int8 NOT NULL,
    "resident_id" int8 NOT NULL,
    "disease_type" int2 NOT NULL,
    "source_item_id" int8 DEFAULT NULL,
    "abnormal_type" int2 NOT NULL,
    "is_critical" bool NOT NULL DEFAULT false,
    "confirmed_by" int8 NOT NULL,
    "confirmed_time" timestamp NOT NULL,
    "disposal_code" int2 DEFAULT NULL,
    "disposal_action" varchar(200) DEFAULT NULL,
    "status" int2 NOT NULL DEFAULT 1,
    "owner_user_id" int8 DEFAULT NULL,
    "revisit_due_date" date DEFAULT NULL,
    "close_result" int2 DEFAULT NULL,
    "closed_by" int8 DEFAULT NULL,
    "closed_time" timestamp DEFAULT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    "update_user" int8 DEFAULT NULL,
    "update_time" timestamp DEFAULT NULL,
    "deleted" int8 NOT NULL DEFAULT 0,
    PRIMARY KEY ("id")
);
CREATE INDEX IF NOT EXISTS "idx_abnormal_tenant_id" ON "cd_abnormal" ("tenant_id");
CREATE INDEX IF NOT EXISTS "idx_abnormal_owner_status" ON "cd_abnormal" ("owner_user_id", "status");
CREATE INDEX IF NOT EXISTS "idx_abnormal_enrollment_id" ON "cd_abnormal" ("enrollment_id");
CREATE INDEX IF NOT EXISTS "idx_abnormal_resident_id" ON "cd_abnormal" ("resident_id");
CREATE INDEX IF NOT EXISTS "idx_abnormal_source_item_id" ON "cd_abnormal" ("source_item_id");
CREATE INDEX IF NOT EXISTS "idx_abnormal_create_user" ON "cd_abnormal" ("create_user");
CREATE INDEX IF NOT EXISTS "idx_abnormal_update_user" ON "cd_abnormal" ("update_user");
CREATE INDEX IF NOT EXISTS "idx_abnormal_deleted" ON "cd_abnormal" ("deleted");
COMMENT ON COLUMN "cd_abnormal"."id" IS 'ID';
COMMENT ON COLUMN "cd_abnormal"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_abnormal"."enrollment_id" IS '纳管ID';
COMMENT ON COLUMN "cd_abnormal"."resident_id" IS '居民ID（冗余）';
COMMENT ON COLUMN "cd_abnormal"."disease_type" IS '病种（冗余）';
COMMENT ON COLUMN "cd_abnormal"."source_item_id" IS '发现于哪次服务';
COMMENT ON COLUMN "cd_abnormal"."abnormal_type" IS '类型（1：控制不满意；2：药物不良反应；3：危急情形；4：其他）';
COMMENT ON COLUMN "cd_abnormal"."is_critical" IS '是否危急（系统不作为唯一通知通道）';
COMMENT ON COLUMN "cd_abnormal"."confirmed_by" IS '确认人（有资质人员）';
COMMENT ON COLUMN "cd_abnormal"."confirmed_time" IS '确认时间';
COMMENT ON COLUMN "cd_abnormal"."disposal_code" IS '处置方式（1：现场/电话处置；2：急救转运；3：调整随访；4：其他）';
COMMENT ON COLUMN "cd_abnormal"."disposal_action" IS '已采取行动（简述，不含临床详情）';
COMMENT ON COLUMN "cd_abnormal"."status" IS '状态（1：待处置；2：复访中；3：已转诊；4：已结案）';
COMMENT ON COLUMN "cd_abnormal"."owner_user_id" IS '责任人';
COMMENT ON COLUMN "cd_abnormal"."revisit_due_date" IS '复访期限';
COMMENT ON COLUMN "cd_abnormal"."close_result" IS '结案结果（1：已处置；2：转诊接续；3：无需处置）';
COMMENT ON COLUMN "cd_abnormal"."closed_by" IS '结案人';
COMMENT ON COLUMN "cd_abnormal"."closed_time" IS '结案时间';
COMMENT ON COLUMN "cd_abnormal"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_abnormal"."create_time" IS '创建时间';
COMMENT ON COLUMN "cd_abnormal"."update_user" IS '修改人';
COMMENT ON COLUMN "cd_abnormal"."update_time" IS '修改时间';
COMMENT ON COLUMN "cd_abnormal"."deleted" IS '是否已删除（0：否；id：是）';
COMMENT ON TABLE "cd_abnormal" IS '异常事件表';

CREATE TABLE IF NOT EXISTS "cd_referral" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "enrollment_id" int8 NOT NULL,
    "resident_id" int8 NOT NULL,
    "disease_type" int2 NOT NULL,
    "abnormal_id" int8 DEFAULT NULL,
    "direction" int2 NOT NULL DEFAULT 1,
    "target_org_name" varchar(100) DEFAULT NULL,
    "target_dept" varchar(100) DEFAULT NULL,
    "reason" varchar(200) DEFAULT NULL,
    "issue_status" int2 NOT NULL DEFAULT 1,
    "issued_time" timestamp DEFAULT NULL,
    "receive_status" int2 NOT NULL DEFAULT 1,
    "receive_evidence_type" int2 DEFAULT NULL,
    "receive_evidence_ref" varchar(200) DEFAULT NULL,
    "receive_time" timestamp DEFAULT NULL,
    "follow_status" int2 NOT NULL DEFAULT 1,
    "follow_due_date" date DEFAULT NULL,
    "signoff_status" int2 NOT NULL DEFAULT 0,
    "owner_user_id" int8 DEFAULT NULL,
    "closed_time" timestamp DEFAULT NULL,
    "close_remark" varchar(200) DEFAULT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    "update_user" int8 DEFAULT NULL,
    "update_time" timestamp DEFAULT NULL,
    "deleted" int8 NOT NULL DEFAULT 0,
    PRIMARY KEY ("id")
);
CREATE INDEX IF NOT EXISTS "idx_referral_tenant_id" ON "cd_referral" ("tenant_id");
CREATE INDEX IF NOT EXISTS "idx_referral_owner_follow" ON "cd_referral" ("owner_user_id", "follow_status", "follow_due_date");
CREATE INDEX IF NOT EXISTS "idx_referral_enrollment_id" ON "cd_referral" ("enrollment_id");
CREATE INDEX IF NOT EXISTS "idx_referral_resident_id" ON "cd_referral" ("resident_id");
CREATE INDEX IF NOT EXISTS "idx_referral_abnormal_id" ON "cd_referral" ("abnormal_id");
CREATE INDEX IF NOT EXISTS "idx_referral_create_user" ON "cd_referral" ("create_user");
CREATE INDEX IF NOT EXISTS "idx_referral_update_user" ON "cd_referral" ("update_user");
CREATE INDEX IF NOT EXISTS "idx_referral_deleted" ON "cd_referral" ("deleted");
COMMENT ON COLUMN "cd_referral"."id" IS 'ID';
COMMENT ON COLUMN "cd_referral"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_referral"."enrollment_id" IS '纳管ID';
COMMENT ON COLUMN "cd_referral"."resident_id" IS '居民ID（冗余）';
COMMENT ON COLUMN "cd_referral"."disease_type" IS '病种（冗余）';
COMMENT ON COLUMN "cd_referral"."abnormal_id" IS '关联异常';
COMMENT ON COLUMN "cd_referral"."direction" IS '方向（1：上转；2：下转）';
COMMENT ON COLUMN "cd_referral"."target_org_name" IS '接诊机构';
COMMENT ON COLUMN "cd_referral"."target_dept" IS '接诊科室';
COMMENT ON COLUMN "cd_referral"."reason" IS '转诊原因（不含临床详情）';
COMMENT ON COLUMN "cd_referral"."issue_status" IS '发出状态（1：待发出；2：已发出；3：已撤回）';
COMMENT ON COLUMN "cd_referral"."issued_time" IS '发出时间';
COMMENT ON COLUMN "cd_referral"."receive_status" IS '对端接诊（1：未知；2：已联系；3：已接诊；4：拒收；5：失联）';
COMMENT ON COLUMN "cd_referral"."receive_evidence_type" IS '接诊证据类型（1：电子回执；2：人工证据）';
COMMENT ON COLUMN "cd_referral"."receive_evidence_ref" IS '接诊证据引用/来源';
COMMENT ON COLUMN "cd_referral"."receive_time" IS '接诊时间';
COMMENT ON COLUMN "cd_referral"."follow_status" IS '基层跟进（1：待追踪；2：追踪中；3：已处置）';
COMMENT ON COLUMN "cd_referral"."follow_due_date" IS '基层追踪期限（起点与边界由机构确认）';
COMMENT ON COLUMN "cd_referral"."signoff_status" IS '下转签收（0：不适用；1：待签收；2：已签收）';
COMMENT ON COLUMN "cd_referral"."owner_user_id" IS '责任人';
COMMENT ON COLUMN "cd_referral"."closed_time" IS '人工结案时间';
COMMENT ON COLUMN "cd_referral"."close_remark" IS '结案说明';
COMMENT ON COLUMN "cd_referral"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_referral"."create_time" IS '创建时间';
COMMENT ON COLUMN "cd_referral"."update_user" IS '修改人';
COMMENT ON COLUMN "cd_referral"."update_time" IS '修改时间';
COMMENT ON COLUMN "cd_referral"."deleted" IS '是否已删除（0：否；id：是）';
COMMENT ON TABLE "cd_referral" IS '转诊追踪表';

CREATE TABLE IF NOT EXISTS "cd_referral_follow" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "referral_id" int8 NOT NULL,
    "action_type" int2 NOT NULL,
    "is_compliant" bool NOT NULL DEFAULT false,
    "result" varchar(200) DEFAULT NULL,
    "evidence_type" int2 DEFAULT NULL,
    "evidence_ref" varchar(200) DEFAULT NULL,
    "action_time" timestamp NOT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    PRIMARY KEY ("id")
);
CREATE INDEX IF NOT EXISTS "idx_referral_follow_tenant_id" ON "cd_referral_follow" ("tenant_id");
CREATE INDEX IF NOT EXISTS "idx_referral_follow_referral_time" ON "cd_referral_follow" ("referral_id", "action_time");
COMMENT ON COLUMN "cd_referral_follow"."id" IS 'ID';
COMMENT ON COLUMN "cd_referral_follow"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_referral_follow"."referral_id" IS '转诊ID';
COMMENT ON COLUMN "cd_referral_follow"."action_type" IS '动作（1：联系对端；2：联系居民；3：催办；4：登记回执；5：登记人工证据；6：超时升级；7：撤回；8：下转签收；9：接续安排）';
COMMENT ON COLUMN "cd_referral_follow"."is_compliant" IS '是否合规追踪动作（计入及时率分子）';
COMMENT ON COLUMN "cd_referral_follow"."result" IS '结果（不含临床详情）';
COMMENT ON COLUMN "cd_referral_follow"."evidence_type" IS '证据类型（1：电子回执；2：人工证据）';
COMMENT ON COLUMN "cd_referral_follow"."evidence_ref" IS '证据引用';
COMMENT ON COLUMN "cd_referral_follow"."action_time" IS '动作发生时间';
COMMENT ON COLUMN "cd_referral_follow"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_referral_follow"."create_time" IS '创建时间';
COMMENT ON TABLE "cd_referral_follow" IS '转诊追踪动作表';


-- ───── F 统计与审计 ─────
CREATE TABLE IF NOT EXISTS "cd_stat_batch" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "stat_kind" int2 NOT NULL,
    "metric_code" varchar(40) NOT NULL,
    "disease_type" int2 NOT NULL,
    "team_id" int8 DEFAULT NULL,
    "period_start" date NOT NULL,
    "period_end" date NOT NULL,
    "rule_version_id" int8 NOT NULL,
    "numerator" int4 NOT NULL DEFAULT 0,
    "denominator" int4 NOT NULL DEFAULT 0,
    "excluded_json" jsonb DEFAULT NULL,
    "caliber_note" varchar(500) DEFAULT NULL,
    "status" int2 NOT NULL DEFAULT 1,
    "confirmed_by" int8 DEFAULT NULL,
    "confirmed_time" timestamp DEFAULT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    "update_user" int8 DEFAULT NULL,
    "update_time" timestamp DEFAULT NULL,
    "deleted" int8 NOT NULL DEFAULT 0,
    PRIMARY KEY ("id")
);
CREATE INDEX IF NOT EXISTS "idx_stat_batch_metric_period" ON "cd_stat_batch" ("tenant_id", "metric_code", "period_start");
CREATE INDEX IF NOT EXISTS "idx_stat_batch_create_user" ON "cd_stat_batch" ("create_user");
CREATE INDEX IF NOT EXISTS "idx_stat_batch_update_user" ON "cd_stat_batch" ("update_user");
CREATE INDEX IF NOT EXISTS "idx_stat_batch_deleted" ON "cd_stat_batch" ("deleted");
COMMENT ON COLUMN "cd_stat_batch"."id" IS 'ID';
COMMENT ON COLUMN "cd_stat_batch"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_stat_batch"."stat_kind" IS '类型（1：运营统计；2：公卫正式统计）';
COMMENT ON COLUMN "cd_stat_batch"."metric_code" IS '指标（ON_TIME_RATE/REFERRAL_FOLLOW_RATE/MANAGE_RATE/CONTROL_RATE…）';
COMMENT ON COLUMN "cd_stat_batch"."disease_type" IS '病种（1：原发性高血压；2：2型糖尿病）；跨病种合计由多个批次汇总';
COMMENT ON COLUMN "cd_stat_batch"."team_id" IS '统计范围团队（空表示本机构）';
COMMENT ON COLUMN "cd_stat_batch"."period_start" IS '周期起';
COMMENT ON COLUMN "cd_stat_batch"."period_end" IS '周期止';
COMMENT ON COLUMN "cd_stat_batch"."rule_version_id" IS '口径规则版本';
COMMENT ON COLUMN "cd_stat_batch"."numerator" IS '分子';
COMMENT ON COLUMN "cd_stat_batch"."denominator" IS '分母';
COMMENT ON COLUMN "cd_stat_batch"."excluded_json" IS '单列项计数（无效/取消/转出/失访）';
COMMENT ON COLUMN "cd_stat_batch"."caliber_note" IS '口径说明';
COMMENT ON COLUMN "cd_stat_batch"."status" IS '状态（1：草稿；2：已确认；3：已作废）';
COMMENT ON COLUMN "cd_stat_batch"."confirmed_by" IS '确认人';
COMMENT ON COLUMN "cd_stat_batch"."confirmed_time" IS '确认时间';
COMMENT ON COLUMN "cd_stat_batch"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_stat_batch"."create_time" IS '创建时间';
COMMENT ON COLUMN "cd_stat_batch"."update_user" IS '修改人';
COMMENT ON COLUMN "cd_stat_batch"."update_time" IS '修改时间';
COMMENT ON COLUMN "cd_stat_batch"."deleted" IS '是否已删除（0：否；id：是）';
COMMENT ON TABLE "cd_stat_batch" IS '统计批次表';

CREATE TABLE IF NOT EXISTS "cd_stat_batch_item" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "batch_id" int8 NOT NULL,
    "subject_type" int2 NOT NULL,
    "subject_id" int8 NOT NULL,
    "role" int2 NOT NULL,
    "reason" varchar(100) DEFAULT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    PRIMARY KEY ("id")
);
CREATE INDEX IF NOT EXISTS "idx_stat_batch_item_tenant_id" ON "cd_stat_batch_item" ("tenant_id");
CREATE INDEX IF NOT EXISTS "idx_stat_batch_item_batch_role" ON "cd_stat_batch_item" ("batch_id", "role");
CREATE INDEX IF NOT EXISTS "idx_stat_batch_item_subject" ON "cd_stat_batch_item" ("subject_type", "subject_id");
COMMENT ON COLUMN "cd_stat_batch_item"."id" IS 'ID';
COMMENT ON COLUMN "cd_stat_batch_item"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_stat_batch_item"."batch_id" IS '统计批次ID';
COMMENT ON COLUMN "cd_stat_batch_item"."subject_type" IS '对象类型（1：任务；2：转诊；3：纳管）';
COMMENT ON COLUMN "cd_stat_batch_item"."subject_id" IS '对象ID';
COMMENT ON COLUMN "cd_stat_batch_item"."role" IS '角色（1：分子；2：分母；3：单列-无效；4：单列-取消；5：单列-转出；6：单列-失访）';
COMMENT ON COLUMN "cd_stat_batch_item"."reason" IS '说明';
COMMENT ON COLUMN "cd_stat_batch_item"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_stat_batch_item"."create_time" IS '创建时间';
COMMENT ON TABLE "cd_stat_batch_item" IS '统计批次明细表';

CREATE TABLE IF NOT EXISTS "cd_access_grant" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "user_id" int8 NOT NULL,
    "resident_id" int8 DEFAULT NULL,
    "enrollment_id" int8 DEFAULT NULL,
    "grant_type" int2 NOT NULL,
    "purpose" varchar(100) NOT NULL,
    "valid_from" timestamp NOT NULL,
    "valid_to" timestamp NOT NULL,
    "status" int2 NOT NULL DEFAULT 1,
    "approved_by" int8 DEFAULT NULL,
    "revoke_time" timestamp DEFAULT NULL,
    "revoke_reason" varchar(200) DEFAULT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    "update_user" int8 DEFAULT NULL,
    "update_time" timestamp DEFAULT NULL,
    "deleted" int8 NOT NULL DEFAULT 0,
    PRIMARY KEY ("id")
);
CREATE INDEX IF NOT EXISTS "idx_access_grant_tenant_id" ON "cd_access_grant" ("tenant_id");
CREATE INDEX IF NOT EXISTS "idx_access_grant_user_resident" ON "cd_access_grant" ("user_id", "resident_id", "status");
CREATE INDEX IF NOT EXISTS "idx_access_grant_resident_user" ON "cd_access_grant" ("resident_id", "user_id", "status");
CREATE INDEX IF NOT EXISTS "idx_access_grant_enrollment_id" ON "cd_access_grant" ("enrollment_id");
CREATE INDEX IF NOT EXISTS "idx_access_grant_create_user" ON "cd_access_grant" ("create_user");
CREATE INDEX IF NOT EXISTS "idx_access_grant_update_user" ON "cd_access_grant" ("update_user");
CREATE INDEX IF NOT EXISTS "idx_access_grant_deleted" ON "cd_access_grant" ("deleted");
COMMENT ON COLUMN "cd_access_grant"."id" IS 'ID';
COMMENT ON COLUMN "cd_access_grant"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_access_grant"."user_id" IS '被授权用户';
COMMENT ON COLUMN "cd_access_grant"."resident_id" IS '居民ID';
COMMENT ON COLUMN "cd_access_grant"."enrollment_id" IS '纳管ID（可只授权到某病种）';
COMMENT ON COLUMN "cd_access_grant"."grant_type" IS '类型（1：查阅；2：操作；3：交接后保留查阅）';
COMMENT ON COLUMN "cd_access_grant"."purpose" IS '用途';
COMMENT ON COLUMN "cd_access_grant"."valid_from" IS '有效期起';
COMMENT ON COLUMN "cd_access_grant"."valid_to" IS '有效期止';
COMMENT ON COLUMN "cd_access_grant"."status" IS '状态（1：有效；2：已撤销；3：已过期）';
COMMENT ON COLUMN "cd_access_grant"."approved_by" IS '批准人';
COMMENT ON COLUMN "cd_access_grant"."revoke_time" IS '撤销时间';
COMMENT ON COLUMN "cd_access_grant"."revoke_reason" IS '撤销原因';
COMMENT ON COLUMN "cd_access_grant"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_access_grant"."create_time" IS '创建时间';
COMMENT ON COLUMN "cd_access_grant"."update_user" IS '修改人';
COMMENT ON COLUMN "cd_access_grant"."update_time" IS '修改时间';
COMMENT ON COLUMN "cd_access_grant"."deleted" IS '是否已删除（0：否；id：是）';
COMMENT ON TABLE "cd_access_grant" IS '患者级访问授权表';

CREATE TABLE IF NOT EXISTS "cd_audit_log" (
    "id" int8 NOT NULL,
    "tenant_id" int8 NOT NULL DEFAULT 0,
    "user_id" int8 NOT NULL,
    "action" int2 NOT NULL,
    "object_type" varchar(30) NOT NULL,
    "object_id" int8 NOT NULL,
    "resident_id" int8 DEFAULT NULL,
    "result" int2 NOT NULL,
    "deny_reason" varchar(30) DEFAULT NULL,
    "client_ip" varchar(45) DEFAULT NULL,
    "request_id" varchar(64) DEFAULT NULL,
    "occur_time" timestamp NOT NULL,
    "create_user" int8 NOT NULL,
    "create_time" timestamp NOT NULL,
    PRIMARY KEY ("id")
);
CREATE INDEX IF NOT EXISTS "idx_audit_log_tenant_id" ON "cd_audit_log" ("tenant_id");
CREATE INDEX IF NOT EXISTS "idx_audit_log_resident_time" ON "cd_audit_log" ("resident_id", "occur_time");
CREATE INDEX IF NOT EXISTS "idx_audit_log_user_time" ON "cd_audit_log" ("user_id", "occur_time");
CREATE INDEX IF NOT EXISTS "idx_audit_log_action_time" ON "cd_audit_log" ("action", "occur_time");
COMMENT ON COLUMN "cd_audit_log"."id" IS 'ID';
COMMENT ON COLUMN "cd_audit_log"."tenant_id" IS '租户ID';
COMMENT ON COLUMN "cd_audit_log"."user_id" IS '操作者';
COMMENT ON COLUMN "cd_audit_log"."action" IS '操作（1：查阅；2：新增；3：修改；4：更正；5：授权变更；6：导出；7：拒绝访问；8：归档提交）';
COMMENT ON COLUMN "cd_audit_log"."object_type" IS '对象类型';
COMMENT ON COLUMN "cd_audit_log"."object_id" IS '内部记录标识';
COMMENT ON COLUMN "cd_audit_log"."resident_id" IS '居民ID';
COMMENT ON COLUMN "cd_audit_log"."result" IS '结果（1：成功；2：拒绝；3：失败）';
COMMENT ON COLUMN "cd_audit_log"."deny_reason" IS '拒绝原因编码';
COMMENT ON COLUMN "cd_audit_log"."client_ip" IS '客户端IP';
COMMENT ON COLUMN "cd_audit_log"."request_id" IS '请求标识';
COMMENT ON COLUMN "cd_audit_log"."occur_time" IS '发生时间';
COMMENT ON COLUMN "cd_audit_log"."create_user" IS '创建人';
COMMENT ON COLUMN "cd_audit_log"."create_time" IS '创建时间';
COMMENT ON TABLE "cd_audit_log" IS '患者级审计日志表';

