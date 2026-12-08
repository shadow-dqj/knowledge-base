# -*- coding: utf-8 -*-
"""慢病管理一期表结构定义（单一事实源）。

build.py 由此生成：数据字典、MySQL DDL 草案、Mermaid ER、表结构图/ER 图 SVG。
约定对齐 ContiNew Admin：bigint 主键、create_*/update_*/deleted(0=未删,id=已删)、
行级租户 tenant_id、不建物理外键（逻辑外键）。
"""

# 列：c(名称, 类型, 注释, *标记)  标记：nn 非空；d=默认值；fk=表.列；uq 单列唯一(仅图示)
def c(name, typ, comment, *flags):
    return {"name": name, "type": typ, "comment": comment, "flags": list(flags)}

# 低频外键不建索引（逻辑外键无自动索引，其余外键列必须有以它开头的索引，build.py 自检）
NO_INDEX_OK = {
    ("cd_enrollment", "rule_version_id"), ("cd_task", "rule_version_id"),
    ("cd_stat_batch", "rule_version_id"), ("cd_stat_batch", "team_id"),
    ("cd_archive_record", "supersedes_id"),
}
# 自由文本列约定：只写原因、依据、引用，不写临床详情；由应用层限制长度并提示。

DOMAINS = {
    "A": "居民与合规",
    "B": "纳管与责任",
    "C": "任务与规则",
    "D": "服务记录与归档",
    "E": "异常与转诊",
    "F": "统计与审计",
}

TABLES = []

def table(name, cn, domain, kind, purpose, req, cols, uniques=(), indexes=(), show=None, notes=""):
    TABLES.append(dict(name=name, cn=cn, domain=domain, kind=kind, purpose=purpose, req=req,
                       cols=cols, uniques=list(uniques), indexes=list(indexes),
                       show=show, notes=notes))

# ───────────── A 居民与合规 ─────────────
table("cd_resident", "居民主档", "A", "full",
      "试点机构授权范围内的居民主档，一人一主档；身份证与电话字段加密，匹配用摘要。",
      "REQ-01",
      [
       c("archive_no", "varchar(64)", "权威档案标识（公卫档案号）"),
       c("name", "varchar(50)", "姓名", "nn"),
       c("gender", "tinyint UNSIGNED", "性别（0：未知；1：男；2：女）", "nn", "d=0"),
       c("birth_date", "date", "出生日期", "nn"),
       c("id_card_enc", "varchar(256)", "身份证号（字段加密）"),
       c("id_card_hash", "char(64)", "身份证号匹配摘要（HMAC-SHA256，不可逆）"),
       c("phone_enc", "varchar(256)", "联系电话（字段加密）"),
       c("phone_tail", "char(4)", "电话尾号（展示与粗匹配）"),
       c("address", "varchar(200)", "居住地（街道级）"),
       c("source_system", "varchar(50)", "档案来源系统"),
       c("verify_status", "tinyint UNSIGNED", "核验状态（1：待核验；2：已关联；3：身份争议冻结）", "nn", "d=1"),
       c("verified_by", "bigint", "核验人", "fk=sys_user.id"),
       c("verified_time", "datetime", "核验时间"),
      ],
      uniques=[("uk_tenant_archive_no", ["tenant_id", "archive_no", "deleted"])],
      indexes=[("idx_id_card_hash", ["tenant_id", "id_card_hash"]), ("idx_name_birth", ["name", "birth_date"])],
      show=["id", "tenant_id", "archive_no", "name", "birth_date", "id_card_hash", "verify_status"],
      notes="不以姓名、电话单独判定同一人；疑似重复进入 cd_resident_dup_suspect，未经核验不得自动合并。")

table("cd_resident_contact", "居民联系人/代理人", "A", "full",
      "居民联系人与授权代理人。联系人不自动取得健康数据查阅权，代理需有范围和有效期。",
      "REQ-07",
      [
       c("resident_id", "bigint", "居民ID", "nn", "fk=cd_resident.id"),
       c("name", "varchar(50)", "姓名", "nn"),
       c("relation", "tinyint UNSIGNED", "关系（1：配偶；2：子女；3：父母；4：其他）", "nn", "d=4"),
       c("phone_enc", "varchar(256)", "联系电话（字段加密）"),
       c("is_agent", "bit(1)", "是否授权代理人", "nn", "d=0"),
       c("agent_scope", "varchar(200)", "代理范围"),
       c("agent_valid_from", "date", "代理起始日"),
       c("agent_valid_to", "date", "代理截止日"),
       c("evidence_ref", "varchar(200)", "授权凭证引用"),
      ],
      indexes=[("idx_resident_id", ["resident_id"])],
      show=["id", "resident_id", "name", "relation", "is_agent", "agent_valid_to"])

table("cd_resident_dup_suspect", "疑似重复居民", "A", "full",
      "疑似重复居民的人工核验队列，人工确认前不自动合并。",
      "REQ-01 / AC-01",
      [
       c("resident_id_a", "bigint", "居民A", "nn", "fk=cd_resident.id"),
       c("resident_id_b", "bigint", "居民B", "nn", "fk=cd_resident.id"),
       c("match_basis", "varchar(200)", "匹配依据（如同名同龄、电话尾号相同）"),
       c("status", "tinyint UNSIGNED", "状态（1：待核验；2：确认不同人；3：确认同一人待合并；4：已人工合并）", "nn", "d=1"),
       c("handled_by", "bigint", "核验人", "fk=sys_user.id"),
       c("handled_time", "datetime", "核验时间"),
       c("handle_remark", "varchar(200)", "核验说明"),
      ],
      uniques=[("uk_pair", ["resident_id_a", "resident_id_b", "deleted"])],
      indexes=[("idx_status", ["tenant_id", "status"]), ("idx_resident_b", ["resident_id_b"])],
      show=["id", "resident_id_a", "resident_id_b", "match_basis", "status", "handled_by"])

table("cd_consent", "个人信息处理依据", "A", "full",
      "按处理目的登记合法依据与单独同意，支持撤回；试点上线前的合规门槛。",
      "REQ-07",
      [
       c("resident_id", "bigint", "居民ID", "nn", "fk=cd_resident.id"),
       c("purpose", "varchar(100)", "处理目的", "nn"),
       c("legal_basis", "tinyint UNSIGNED", "合法依据（1：个人同意；2：法定职责；3：其他法定依据）", "nn"),
       c("consent_status", "tinyint UNSIGNED", "状态（1：有效；2：已撤回；3：已过期）", "nn", "d=1"),
       c("consent_time", "datetime", "取得时间"),
       c("withdraw_time", "datetime", "撤回时间"),
       c("valid_to", "date", "有效期至"),
       c("scope", "varchar(500)", "字段范围与接收方编码（不含居民信息）"),
       c("evidence_ref", "varchar(200)", "同意书凭证引用"),
      ],
      indexes=[("idx_resident_purpose", ["resident_id", "purpose"])],
      show=["id", "resident_id", "purpose", "legal_basis", "consent_status", "valid_to"])

table("cd_resident_account", "居民端账号绑定", "A", "full",
      "居民/患者小程序与居民主档的实名绑定关系；支持本人与授权代理人绑定，登录凭据使用不可逆摘要，手机号字段加密。",
      "REQ-07 / I1 / I4",
      [
       c("resident_id", "bigint", "居民ID", "nn", "fk=cd_resident.id"),
       c("contact_id", "bigint", "代理人记录ID（bind_role=2 时关联 cd_resident_contact）", "fk=cd_resident_contact.id"),
       c("bind_role", "tinyint UNSIGNED", "绑定身份（1：居民本人；2：授权代理人/家属）", "nn", "d=1"),
       c("channel", "tinyint UNSIGNED", "登录渠道（1：微信小程序；2：手机号验证码；3：App）", "nn", "d=1"),
       c("openid_hash", "char(64)", "微信OpenID摘要（HMAC-SHA256，不可逆）"),
       c("unionid_hash", "char(64)", "微信UnionID摘要（HMAC-SHA256，不可逆）"),
       c("phone_enc", "varchar(256)", "登录手机号（字段加密）"),
       c("phone_hash", "char(64)", "登录手机号匹配摘要（HMAC-SHA256，不可逆）"),
       c("phone_tail", "char(4)", "手机号尾号（展示用）"),
       c("verify_status", "tinyint UNSIGNED", "实名绑定状态（1：待核验；2：已绑定；3：已解绑；4：已冻结）", "nn", "d=1"),
       c("verified_time", "datetime", "绑定核验时间"),
       c("unbind_time", "datetime", "解绑时间"),
       c("unbind_reason", "varchar(200)", "解绑或冻结原因（不含临床详情）"),
       c("last_login_time", "datetime", "最近登录时间"),
      ],
      uniques=[("uk_tenant_channel_openid", ["tenant_id", "channel", "openid_hash", "deleted"]),
               ("uk_tenant_resident_role_phone", ["tenant_id", "resident_id", "bind_role", "phone_hash", "deleted"])],
      indexes=[("idx_resident_id", ["resident_id"]), ("idx_contact_id", ["contact_id"]),
               ("idx_phone_hash", ["tenant_id", "phone_hash"])],
      show=["id", "resident_id", "contact_id", "bind_role", "channel", "verify_status"],
      notes="居民端账号与机构员工账号（sys_user）严格隔离；代理人访问仍须校验 cd_resident_contact 代理范围与有效期，以及 cd_consent 有效依据。")

# ───────────── B 纳管与责任 ─────────────
table("cd_team", "随访团队", "B", "full",
      "家庭医生/随访团队；患者归属按团队与责任人确定，不用通用组织树代替。",
      "REQ-01 / REQ-02",
      [
       c("name", "varchar(50)", "团队名称", "nn"),
       c("leader_user_id", "bigint", "团队负责人（公卫负责人）", "fk=sys_user.id"),
       c("status", "tinyint UNSIGNED", "状态（1：启用；2：禁用）", "nn", "d=1"),
       c("description", "varchar(200)", "描述"),
      ],
      uniques=[("uk_tenant_name", ["tenant_id", "name", "deleted"])],
      show=["id", "tenant_id", "name", "leader_user_id", "status"])

table("cd_team_member", "团队成员", "B", "full",
      "团队成员及角色；代管资格用于突发离岗时指定代管。",
      "REQ-01 / REQ-07",
      [
       c("team_id", "bigint", "团队ID", "nn", "fk=cd_team.id"),
       c("user_id", "bigint", "用户ID", "nn", "fk=sys_user.id"),
       c("member_role", "tinyint UNSIGNED", "成员角色（1：家庭医生；2：护士；3：公卫负责人；4：随访成员）", "nn"),
       c("is_custodian", "bit(1)", "是否具备代管资格", "nn", "d=0"),
       c("join_date", "date", "加入日期", "nn"),
       c("leave_date", "date", "离开日期"),
      ],
      uniques=[("uk_team_user", ["team_id", "user_id", "deleted"])],
      indexes=[("idx_user_id", ["user_id"])],
      show=["id", "team_id", "user_id", "member_role", "is_custodian", "leave_date"])

table("cd_enrollment", "病种纳管关系", "B", "full",
      "居民在某病种上的纳管关系；同一居民多病种为多条独立记录，复纳走新一轮（cycle_no）。",
      "REQ-01 / REQ-02 / REQ-03",
      [
       c("resident_id", "bigint", "居民ID", "nn", "fk=cd_resident.id"),
       c("disease_type", "tinyint UNSIGNED", "病种（1：原发性高血压；2：2型糖尿病）", "nn"),
       c("cycle_no", "int UNSIGNED", "纳管轮次（复纳递增）", "nn", "d=1"),
       c("status", "tinyint UNSIGNED", "状态（1：待核验；2：在管；3：暂停；4：转出；5：退出）", "nn", "d=1"),
       c("team_id", "bigint", "归属团队", "fk=cd_team.id"),
       c("owner_user_id", "bigint", "责任人", "fk=sys_user.id"),
       c("custodian_user_id", "bigint", "代管人", "fk=sys_user.id"),
       c("diagnosis_evidence_ref", "varchar(200)", "确诊依据引用"),
       c("diagnosis_date", "date", "确诊日期"),
       c("source", "tinyint UNSIGNED", "来源（1：名册导入；2：新建核验；3：转入）", "nn", "d=2"),
       c("service_org_name", "varchar(100)", "服务机构"),
       c("archive_mode", "tinyint UNSIGNED", "归档模式（1：授权写回；2：仅任务追踪）", "nn", "d=2"),
       c("risk_grade", "tinyint UNSIGNED", "分级（1：绿；2：黄；3：红），规则由机构确认"),
       c("rule_version_id", "bigint", "适用规则版本", "fk=cd_rule_version.id"),
       c("start_date", "date", "纳管起始日"),
       c("end_date", "date", "纳管结束日"),
       c("exit_reason", "tinyint UNSIGNED", "转出/退出原因（1：死亡；2：迁出；3：失访；4：拒绝管理；5：确诊排除；6：其他）"),
       c("lost_status", "tinyint UNSIGNED", "失访状态（0：未失访；1：疑似失访；2：已认定失访）；认定须授权人员确认，不凭多次未接通自动认定", "nn", "d=0"),
       c("lost_time", "datetime", "失访认定时间"),
      ],
      uniques=[("uk_resident_disease_cycle", ["resident_id", "disease_type", "cycle_no", "deleted"])],
      indexes=[("idx_team_status", ["team_id", "status"]), ("idx_owner_status", ["owner_user_id", "status"])],
      show=["id", "resident_id", "disease_type", "cycle_no", "status", "team_id", "owner_user_id", "archive_mode"],
      notes="状态变化一律写 cd_enrollment_event，不物理删除历史服务。")

table("cd_enrollment_event", "纳管事件历史", "B", "append",
      "纳管状态与责任变化的追加式历史；同时保存业务生效时间与录入时间，允许迟报。",
      "REQ-01 / §5",
      [
       c("enrollment_id", "bigint", "纳管ID", "nn", "fk=cd_enrollment.id"),
       c("event_type", "tinyint UNSIGNED", "事件（1：启动；2：暂停；3：恢复；4：转入；5：转出；6：退出；7：责任变更；8：分级调整；9：失访认定；10：失访解除）", "nn"),
       c("from_status", "tinyint UNSIGNED", "原纳管状态（1：待核验；2：在管；3：暂停；4：转出；5：退出）"),
       c("to_status", "tinyint UNSIGNED", "新纳管状态（取值同原纳管状态）"),
       c("effective_time", "datetime", "业务生效时间", "nn"),
       c("reason_code", "tinyint UNSIGNED", "原因编码（取值同 cd_enrollment.exit_reason）"),
       c("reason", "varchar(200)", "原因说明（不含临床详情）"),
       c("source", "tinyint UNSIGNED", "来源（1：正式名册；2：凭证；3：人工核实）", "nn"),
       c("evidence_ref", "varchar(200)", "证据引用"),
      ],
      indexes=[("idx_enrollment_time", ["enrollment_id", "effective_time"])],
      show=["id", "enrollment_id", "event_type", "from_status", "to_status", "effective_time", "create_user", "create_time"])

table("cd_handover", "责任交接", "B", "full",
      "责任转派与代管交接，可针对纳管整体或单个任务/异常/转诊；接收方确认前原经办仍负责，未签收进入负责人队列。",
      "REQ-01 / REQ-02 / AC-02",
      [
       c("enrollment_id", "bigint", "纳管ID", "nn", "fk=cd_enrollment.id"),
       c("object_type", "tinyint UNSIGNED", "交接对象（1：纳管整体含全部未完成事项；2：任务；3：异常；4：转诊）", "nn", "d=1"),
       c("object_id", "bigint", "对象ID（object_type=1 时为空）"),
       c("handover_type", "tinyint UNSIGNED", "类型（1：转派；2：代管）", "nn"),
       c("from_user_id", "bigint", "原经办人", "nn", "fk=sys_user.id"),
       c("to_user_id", "bigint", "接收人", "nn", "fk=sys_user.id"),
       c("status", "tinyint UNSIGNED", "状态（1：待签收；2：已签收；3：已拒绝；4：已撤回；5：超时升级）", "nn", "d=1"),
       c("reason", "varchar(200)", "交接原因"),
       c("submit_time", "datetime", "发起时间", "nn"),
       c("confirm_time", "datetime", "签收时间"),
       c("escalated_to", "bigint", "升级接手人（公卫负责人）", "fk=sys_user.id"),
       c("end_time", "datetime", "代管结束时间"),
      ],
      indexes=[("idx_to_status", ["to_user_id", "status"]), ("idx_enrollment_id", ["enrollment_id"]),
               ("idx_object", ["object_type", "object_id"])],
      show=["id", "enrollment_id", "object_type", "object_id", "from_user_id", "to_user_id", "status", "submit_time"],
      notes="签收前原经办仍负责；签收后由应用层同步更新对象的 owner_user_id，并写入 cd_task_log / cd_enrollment_event。")

# ───────────── C 任务与规则 ─────────────
table("cd_rule_version", "规则版本", "C", "full",
      "病种频次、分级、阈值、计时起点的版本化配置；规则变更不静默重算已确认历史。",
      "REQ-03 / REQ-06 / §7",
      [
       c("disease_type", "tinyint UNSIGNED", "病种（1：原发性高血压；2：2型糖尿病）", "nn"),
       c("version_no", "varchar(30)", "版本号", "nn"),
       c("rule_name", "varchar(100)", "规则名称", "nn"),
       c("source_type", "tinyint UNSIGNED", "来源（1：国家基线；2：地方规则；3：机构确认）", "nn"),
       c("region_code", "varchar(12)", "适用地区编码"),
       c("rule_content", "json", "规则内容（频次、分级、阈值、计时起点、有效性条件）", "nn"),
       c("effective_from", "date", "生效日", "nn"),
       c("effective_to", "date", "失效日"),
       c("status", "tinyint UNSIGNED", "状态（1：草稿；2：生效；3：禁用）", "nn", "d=1"),
       c("approved_by", "bigint", "确认人", "fk=sys_user.id"),
       c("approved_time", "datetime", "确认时间"),
      ],
      uniques=[("uk_disease_version", ["tenant_id", "disease_type", "version_no", "deleted"])],
      show=["id", "disease_type", "version_no", "source_type", "region_code", "effective_from", "status"])

table("cd_task", "随访任务", "C", "full",
      "工作台待办的统一载体。原到期日不可覆盖；逾期由期限与状态实时判定，不存列；完成不等于正式归档。",
      "REQ-02 / REQ-04 / REQ-05",
      [
       c("enrollment_id", "bigint", "纳管ID", "nn", "fk=cd_enrollment.id"),
       c("resident_id", "bigint", "居民ID（冗余便于查询）", "nn", "fk=cd_resident.id"),
       c("disease_type", "tinyint UNSIGNED", "病种（冗余）", "nn"),
       c("task_type", "tinyint UNSIGNED", "类型（1：常规随访；2：年度体检；3：血糖检测；4：异常复访；5：转诊追踪；6：归档核对；7：纳管核验）", "nn"),
       c("plan_key", "varchar(64)", "计划实例键（如 2027-Q1；异常/转诊类为对应ID），防重复生成", "nn"),
       c("original_due_date", "date", "原到期日（不可覆盖）", "nn"),
       c("current_due_date", "date", "当前到期日（改约后）", "nn"),
       c("status", "tinyint UNSIGNED", "状态（1：待分派；2：待处理；3：跟进中；4：已完成；5：已取消）", "nn", "d=1"),
       c("owner_user_id", "bigint", "责任人", "fk=sys_user.id"),
       c("custodian_user_id", "bigint", "代管人", "fk=sys_user.id"),
       c("source_ref_type", "tinyint UNSIGNED", "来源对象类型（1：异常；2：转诊；3：服务记录；4：归档），多态引用不建外键"),
       c("source_ref_id", "bigint", "来源ID"),
       c("completed_time", "datetime", "服务发生时间（按事实，非点击时间）"),
       c("cancel_reason", "varchar(200)", "取消原因"),
       c("rule_version_id", "bigint", "生成所用规则版本", "fk=cd_rule_version.id"),
      ],
      uniques=[("uk_enrollment_type_plan", ["enrollment_id", "task_type", "plan_key", "deleted"])],
      indexes=[("idx_owner_status_due", ["owner_user_id", "status", "current_due_date"]),
               ("idx_tenant_status_due", ["tenant_id", "status", "current_due_date"]),
               ("idx_resident_id", ["resident_id"])],
      show=["id", "enrollment_id", "task_type", "plan_key", "original_due_date", "current_due_date", "status", "rule_version_id"],
      notes="唯一键 uk_enrollment_type_plan 保证重复运行或补偿不产生第二条同类任务。任务与服务记录只保留 cd_service_record.task_id 一个方向；异常复访、转诊追踪/接续任务通过 source_ref 反查。")

table("cd_task_log", "任务动作历史", "C", "append",
      "任务分派、改约、联系尝试、完成、取消的追加式历史；联系尝试不算完成。",
      "REQ-02 / AC-02 / AC-11",
      [
       c("task_id", "bigint", "任务ID", "nn", "fk=cd_task.id"),
       c("action", "tinyint UNSIGNED", "动作（1：生成；2：分派；3：转派；4：改约；5：联系尝试；6：完成；7：取消；8：重开；9：升级）", "nn"),
       c("contact_result", "tinyint UNSIGNED", "联系结果（1：未接通；2：拒访；3：改约；4：爽约；5：迁出；6：死亡）"),
       c("from_due_date", "date", "改约前到期日"),
       c("to_due_date", "date", "改约后到期日"),
       c("from_user_id", "bigint", "原责任人"),
       c("to_user_id", "bigint", "新责任人"),
       c("reason", "varchar(200)", "原因（不含临床详情）"),
       c("occur_time", "datetime", "业务发生时间", "nn"),
      ],
      indexes=[("idx_task_time", ["task_id", "occur_time"])],
      show=["id", "task_id", "action", "contact_result", "from_due_date", "to_due_date", "occur_time", "create_user"])

# ───────────── D 服务记录与归档 ─────────────
table("cd_service_record", "服务接触", "D", "full",
      "一次服务接触（时间、地点、方式、执行人）；仅联系未接通不入此表，记在任务历史。",
      "REQ-03",
      [
       c("resident_id", "bigint", "居民ID", "nn", "fk=cd_resident.id"),
       c("task_id", "bigint", "关联任务", "fk=cd_task.id"),
       c("contact_mode", "tinyint UNSIGNED", "方式（1：面对面；2：电话；3：上门；4：线上；5：门诊）", "nn"),
       c("service_time", "datetime", "服务发生时间", "nn"),
       c("place", "varchar(100)", "地点"),
       c("executor_user_id", "bigint", "执行人", "nn", "fk=sys_user.id"),
       c("record_status", "tinyint UNSIGNED", "状态（1：草稿；2：已确认服务）", "nn", "d=1"),
       c("confirmed_by", "bigint", "确认人（有资质人员）", "fk=sys_user.id"),
       c("confirmed_time", "datetime", "确认时间"),
      ],
      indexes=[("idx_resident_time", ["resident_id", "service_time"]), ("idx_task_id", ["task_id"])],
      show=["id", "resident_id", "task_id", "contact_mode", "service_time", "executor_user_id", "record_status"],
      notes="电话联系与居家自测不得标为面对面随访。")

table("cd_service_item", "分病种服务记录", "D", "full",
      "同一次接触下按病种/服务类型分别登记，分别校验、归档、计数；两病共管共享接触字段。",
      "REQ-03 / AC-03 / AC-04",
      [
       c("record_id", "bigint", "服务接触ID", "nn", "fk=cd_service_record.id"),
       c("enrollment_id", "bigint", "纳管ID", "nn", "fk=cd_enrollment.id"),
       c("disease_type", "tinyint UNSIGNED", "病种（冗余）", "nn"),
       c("service_type", "tinyint UNSIGNED", "服务类型（1：随访；2：年度体检；3：血糖检测）", "nn"),
       c("form_mode", "tinyint UNSIGNED", "表单模式（1：写回完整表单；2：仅登记结果）", "nn"),
       c("item_status", "tinyint UNSIGNED", "状态（1：草稿；2：已确认；3：已作废）", "nn", "d=1"),
       c("result_code", "tinyint UNSIGNED", "结果（1：满足完整性；2：待补全；3：已登记待核验）", "nn", "d=2"),
       c("missing_fields", "varchar(500)", "缺项清单（字段编码）"),
       c("conclusion_code", "tinyint UNSIGNED", "结论（1：控制满意；2：控制不满意；3：发现异常）"),
       c("form_data", "json", "规范表单内容（仅写回模式；不用于追踪模式）"),
       c("next_follow_date", "date", "下次随访日期"),
      ],
      uniques=[("uk_record_disease_service", ["record_id", "disease_type", "service_type", "deleted"])],
      indexes=[("idx_enrollment_id", ["enrollment_id"])],
      show=["id", "record_id", "enrollment_id", "disease_type", "service_type", "form_mode", "item_status", "result_code"],
      notes="form_data 含临床内容，须按 REQ-07 控制访问，普通日志不得输出。")

table("cd_service_measure", "服务指标", "D", "full",
      "服务中的测量指标；缺测、无法获取、未询问与正常值分开，不填零或默认正常。",
      "REQ-03",
      [
       c("item_id", "bigint", "分病种服务记录ID", "nn", "fk=cd_service_item.id"),
       c("measure_code", "varchar(30)", "指标编码（SBP/DBP/FBG/WEIGHT/WAIST/HR…）", "nn"),
       c("value_state", "tinyint UNSIGNED", "取值状态（1：已测量；2：缺测；3：无法获取；4：未询问）", "nn", "d=1"),
       c("value_num", "decimal(8,2)", "数值（仅已测量时有值）"),
       c("unit", "varchar(10)", "单位"),
       c("source", "tinyint UNSIGNED", "来源（1：现场测量；2：居民自报；3：设备）", "nn", "d=1"),
       c("measured_time", "datetime", "测量时间"),
      ],
      uniques=[("uk_item_measure", ["item_id", "measure_code", "deleted"])],
      show=["id", "item_id", "measure_code", "value_state", "value_num", "unit", "source", "measured_time"])

table("cd_archive_record", "归档状态", "D", "full",
      "每条分病种服务记录的正式归档状态；本地保存或请求发出不等于已归档；更正以新版本关联旧版本。",
      "REQ-05 / AC-06 / AC-07",
      [
       c("item_id", "bigint", "分病种服务记录ID", "nn", "fk=cd_service_item.id"),
       c("enrollment_id", "bigint", "纳管ID", "nn", "fk=cd_enrollment.id"),
       c("version_no", "int UNSIGNED", "版本号（更正递增）", "nn", "d=1"),
       c("current_flag", "tinyint UNSIGNED", "当前有效版本标记（1：当前；空：历史版本），配合唯一键保证每条记录只有一个当前版本"),
       c("archive_mode", "tinyint UNSIGNED", "归档模式（1：授权写回；2：仅任务追踪）", "nn"),
       c("target_system", "varchar(50)", "正式档案系统"),
       c("status", "tinyint UNSIGNED", "状态（1：未提交；2：待确认；3：已归档；4：已拒绝；5：结果未知；6：待核验）", "nn", "d=1"),
       c("receipt_ref", "varchar(100)", "受理号/凭证引用"),
       c("submit_time", "datetime", "提交时间"),
       c("confirm_time", "datetime", "确认时间"),
       c("confirm_by", "bigint", "确认人", "fk=sys_user.id"),
       c("reject_reason", "varchar(200)", "拒绝原因"),
       c("supersedes_id", "bigint", "被更正的旧版本", "fk=cd_archive_record.id"),
       c("correction_reason", "varchar(200)", "更正原因"),
       c("owner_user_id", "bigint", "核对责任人", "fk=sys_user.id"),
      ],
      uniques=[("uk_item_version", ["item_id", "version_no", "deleted"]), ("uk_item_current", ["item_id", "current_flag", "deleted"])],
      indexes=[("idx_status_owner", ["tenant_id", "status", "owner_user_id"]), ("idx_enrollment_id", ["enrollment_id"])],
      show=["id", "item_id", "version_no", "current_flag", "status", "receipt_ref", "supersedes_id", "owner_user_id"],
      notes="更正时旧版本 current_flag 置空、新版本置 1（唯一键允许多个空值）。已拒绝与结果未知进入待核对队列；状态未知时先对账，不自动重发，也不人工新建正式记录。")

table("cd_archive_log", "归档核对历史", "D", "append",
      "提交、对账、人工核查、重试、补录、更正的追加式历史。",
      "REQ-05 / AC-06",
      [
       c("archive_id", "bigint", "归档ID", "nn", "fk=cd_archive_record.id"),
       c("action", "tinyint UNSIGNED", "动作（1：提交；2：对账；3：人工核查；4：重试；5：补录确认；6：更正；7：凭证关联）", "nn"),
       c("result", "tinyint UNSIGNED", "结果（1：成功；2：失败；3：未知）", "nn"),
       c("receipt_ref", "varchar(100)", "受理号/凭证引用"),
       c("reason", "varchar(200)", "说明（不含临床详情）"),
       c("occur_time", "datetime", "发生时间", "nn"),
      ],
      indexes=[("idx_archive_time", ["archive_id", "occur_time"])],
      show=["id", "archive_id", "action", "result", "receipt_ref", "occur_time", "create_user"])

# ───────────── E 异常与转诊 ─────────────
table("cd_abnormal", "异常事件", "E", "full",
      "由有资质人员确认的异常及处置；未处置事项保留责任人和下一步，不随原随访完成/归档而关闭。",
      "REQ-04 / AC-11",
      [
       c("enrollment_id", "bigint", "纳管ID", "nn", "fk=cd_enrollment.id"),
       c("resident_id", "bigint", "居民ID（冗余）", "nn", "fk=cd_resident.id"),
       c("disease_type", "tinyint UNSIGNED", "病种（冗余）", "nn"),
       c("source_item_id", "bigint", "发现于哪次服务", "fk=cd_service_item.id"),
       c("abnormal_type", "tinyint UNSIGNED", "类型（1：控制不满意；2：药物不良反应；3：危急情形；4：其他）", "nn"),
       c("is_critical", "bit(1)", "是否危急（系统不作为唯一通知通道）", "nn", "d=0"),
       c("confirmed_by", "bigint", "确认人（有资质人员）", "nn", "fk=sys_user.id"),
       c("confirmed_time", "datetime", "确认时间", "nn"),
       c("disposal_code", "tinyint UNSIGNED", "处置方式（1：现场/电话处置；2：急救转运；3：调整随访；4：其他）"),
       c("disposal_action", "varchar(200)", "已采取行动（简述，不含临床详情）"),
       c("status", "tinyint UNSIGNED", "状态（1：待处置；2：复访中；3：已转诊；4：已结案）", "nn", "d=1"),
       c("owner_user_id", "bigint", "责任人", "fk=sys_user.id"),
       c("revisit_due_date", "date", "复访期限"),
       c("close_result", "tinyint UNSIGNED", "结案结果（1：已处置；2：转诊接续；3：无需处置）"),
       c("closed_by", "bigint", "结案人", "fk=sys_user.id"),
       c("closed_time", "datetime", "结案时间"),
      ],
      indexes=[("idx_owner_status", ["owner_user_id", "status"]), ("idx_enrollment_id", ["enrollment_id"]),
               ("idx_resident_id", ["resident_id"]), ("idx_source_item_id", ["source_item_id"])],
      show=["id", "enrollment_id", "source_item_id", "abnormal_type", "is_critical", "status", "owner_user_id", "revisit_due_date"],
      notes="结案须有资质人员确认并记录处置结果；未接通只记联系尝试，不算已复访。复访任务通过 cd_task.source_ref 反查。")

table("cd_referral", "转诊追踪", "E", "full",
      "一笔转诊的发出、对端接诊、基层跟进、下转签收分开记录，不共用一个闭环标记；超时不自动结案。",
      "REQ-04 / AC-05 / AC-10 / AC-12",
      [
       c("enrollment_id", "bigint", "纳管ID", "nn", "fk=cd_enrollment.id"),
       c("resident_id", "bigint", "居民ID（冗余）", "nn", "fk=cd_resident.id"),
       c("disease_type", "tinyint UNSIGNED", "病种（冗余）", "nn"),
       c("abnormal_id", "bigint", "关联异常", "fk=cd_abnormal.id"),
       c("direction", "tinyint UNSIGNED", "方向（1：上转；2：下转）", "nn", "d=1"),
       c("target_org_name", "varchar(100)", "接诊机构"),
       c("target_dept", "varchar(100)", "接诊科室"),
       c("reason", "varchar(200)", "转诊原因（不含临床详情）"),
       c("issue_status", "tinyint UNSIGNED", "发出状态（1：待发出；2：已发出；3：已撤回）", "nn", "d=1"),
       c("issued_time", "datetime", "发出时间"),
       c("receive_status", "tinyint UNSIGNED", "对端接诊（1：未知；2：已联系；3：已接诊；4：拒收；5：失联）", "nn", "d=1"),
       c("receive_evidence_type", "tinyint UNSIGNED", "接诊证据类型（1：电子回执；2：人工证据）"),
       c("receive_evidence_ref", "varchar(200)", "接诊证据引用/来源"),
       c("receive_time", "datetime", "接诊时间"),
       c("follow_status", "tinyint UNSIGNED", "基层跟进（1：待追踪；2：追踪中；3：已处置）", "nn", "d=1"),
       c("follow_due_date", "date", "基层追踪期限（起点与边界由机构确认）"),
       c("signoff_status", "tinyint UNSIGNED", "下转签收（0：不适用；1：待签收；2：已签收）", "nn", "d=0"),
       c("owner_user_id", "bigint", "责任人", "fk=sys_user.id"),
       c("closed_time", "datetime", "人工结案时间"),
       c("close_remark", "varchar(200)", "结案说明"),
      ],
      indexes=[("idx_owner_follow", ["owner_user_id", "follow_status", "follow_due_date"]), ("idx_enrollment_id", ["enrollment_id"]),
               ("idx_resident_id", ["resident_id"]), ("idx_abnormal_id", ["abnormal_id"])],
      show=["id", "enrollment_id", "abnormal_id", "direction", "issue_status", "receive_status", "follow_status", "follow_due_date"],
      notes="追踪任务与下转后的接续随访任务，通过 cd_task.source_ref（类型=转诊）反查。")

table("cd_referral_follow", "转诊追踪动作", "E", "append",
      "转诊追踪动作的追加式记录；is_compliant 用于基层转诊追踪及时率，每笔最多计一次。",
      "REQ-04 / REQ-06 / AC-12",
      [
       c("referral_id", "bigint", "转诊ID", "nn", "fk=cd_referral.id"),
       c("action_type", "tinyint UNSIGNED", "动作（1：联系对端；2：联系居民；3：催办；4：登记回执；5：登记人工证据；6：超时升级；7：撤回；8：下转签收；9：接续安排）", "nn"),
       c("is_compliant", "bit(1)", "是否合规追踪动作（计入及时率分子）", "nn", "d=0"),
       c("result", "varchar(200)", "结果（不含临床详情）"),
       c("evidence_type", "tinyint UNSIGNED", "证据类型（1：电子回执；2：人工证据）"),
       c("evidence_ref", "varchar(200)", "证据引用"),
       c("action_time", "datetime", "动作发生时间", "nn"),
      ],
      indexes=[("idx_referral_time", ["referral_id", "action_time"])],
      show=["id", "referral_id", "action_type", "is_compliant", "evidence_type", "action_time", "create_user"])

# ───────────── F 统计与审计 ─────────────
table("cd_stat_batch", "统计批次", "F", "full",
      "按口径固化的统计批次（分子、分母、单列项、规则版本），保证口径可说明、可复核。",
      "REQ-06 / AC-08 / AC-12",
      [
       c("stat_kind", "tinyint UNSIGNED", "类型（1：运营统计；2：公卫正式统计）", "nn"),
       c("metric_code", "varchar(40)", "指标（ON_TIME_RATE/REFERRAL_FOLLOW_RATE/MANAGE_RATE/CONTROL_RATE…）", "nn"),
       c("disease_type", "tinyint UNSIGNED", "病种（1：原发性高血压；2：2型糖尿病）；跨病种合计由多个批次汇总", "nn"),
       c("team_id", "bigint", "统计范围团队（空表示本机构）", "fk=cd_team.id"),
       c("period_start", "date", "周期起", "nn"),
       c("period_end", "date", "周期止", "nn"),
       c("rule_version_id", "bigint", "口径规则版本", "nn", "fk=cd_rule_version.id"),
       c("numerator", "int UNSIGNED", "分子", "nn", "d=0"),
       c("denominator", "int UNSIGNED", "分母", "nn", "d=0"),
       c("excluded_json", "json", "单列项计数（无效/取消/转出/失访）"),
       c("caliber_note", "varchar(500)", "口径说明"),
       c("status", "tinyint UNSIGNED", "状态（1：草稿；2：已确认；3：已作废）", "nn", "d=1"),
       c("confirmed_by", "bigint", "确认人", "fk=sys_user.id"),
       c("confirmed_time", "datetime", "确认时间"),
      ],
      indexes=[("idx_metric_period", ["tenant_id", "metric_code", "period_start"])],
      show=["id", "stat_kind", "metric_code", "period_start", "period_end", "rule_version_id", "numerator", "denominator"],
      notes="仅任务追踪模式只能产出运营统计（stat_kind=1），不得冒充公卫正式报表。")

table("cd_stat_batch_item", "统计批次明细", "F", "append",
      "批次内每个对象的角色（分子/分母/单列），用于列出同批队列并说明口径。",
      "REQ-06 / AC-08",
      [
       c("batch_id", "bigint", "统计批次ID", "nn", "fk=cd_stat_batch.id"),
       c("subject_type", "tinyint UNSIGNED", "对象类型（1：任务；2：转诊；3：纳管）", "nn"),
       c("subject_id", "bigint", "对象ID", "nn"),
       c("role", "tinyint UNSIGNED", "角色（1：分子；2：分母；3：单列-无效；4：单列-取消；5：单列-转出；6：单列-失访）", "nn"),
       c("reason", "varchar(100)", "说明"),
      ],
      indexes=[("idx_batch_role", ["batch_id", "role"]), ("idx_subject", ["subject_type", "subject_id"])],
      show=["id", "batch_id", "subject_type", "subject_id", "role", "reason"])

table("cd_access_grant", "患者级访问授权", "F", "full",
      "归属之外的患者级访问授权（用途、有效期、撤销）；旧经办人不凭历史任务获得档案访问。",
      "REQ-07 / AC-09",
      [
       c("user_id", "bigint", "被授权用户", "nn", "fk=sys_user.id"),
       c("resident_id", "bigint", "居民ID", "fk=cd_resident.id"),
       c("enrollment_id", "bigint", "纳管ID（可只授权到某病种）", "fk=cd_enrollment.id"),
       c("grant_type", "tinyint UNSIGNED", "类型（1：查阅；2：操作；3：交接后保留查阅）", "nn"),
       c("purpose", "varchar(100)", "用途", "nn"),
       c("valid_from", "datetime", "有效期起", "nn"),
       c("valid_to", "datetime", "有效期止", "nn"),
       c("status", "tinyint UNSIGNED", "状态（1：有效；2：已撤销；3：已过期）", "nn", "d=1"),
       c("approved_by", "bigint", "批准人", "fk=sys_user.id"),
       c("revoke_time", "datetime", "撤销时间"),
       c("revoke_reason", "varchar(200)", "撤销原因"),
      ],
      indexes=[("idx_user_resident", ["user_id", "resident_id", "status"]), ("idx_resident_user", ["resident_id", "user_id", "status"]),
               ("idx_enrollment_id", ["enrollment_id"])],
      show=["id", "user_id", "resident_id", "enrollment_id", "grant_type", "purpose", "valid_to", "status"])

table("cd_audit_log", "患者级审计日志", "F", "append",
      "患者级查阅、修改、更正、授权变更、导出、拒绝访问的审计；普通账号不可修改；不含临床正文。",
      "REQ-07 / AC-09",
      [
       c("user_id", "bigint", "操作者", "nn", "fk=sys_user.id"),
       c("action", "tinyint UNSIGNED", "操作（1：查阅；2：新增；3：修改；4：更正；5：授权变更；6：导出；7：拒绝访问；8：归档提交）", "nn"),
       c("object_type", "varchar(30)", "对象类型", "nn"),
       c("object_id", "bigint", "内部记录标识", "nn"),
       c("resident_id", "bigint", "居民ID", "fk=cd_resident.id"),
       c("result", "tinyint UNSIGNED", "结果（1：成功；2：拒绝；3：失败）", "nn"),
       c("deny_reason", "varchar(30)", "拒绝原因编码"),
       c("client_ip", "varchar(45)", "客户端IP"),
       c("request_id", "varchar(64)", "请求标识"),
       c("occur_time", "datetime", "发生时间", "nn"),
      ],
      indexes=[("idx_resident_time", ["resident_id", "occur_time"]), ("idx_user_time", ["user_id", "occur_time"]), ("idx_action_time", ["action", "occur_time"])],
      show=["id", "user_id", "action", "object_type", "object_id", "resident_id", "result", "occur_time"],
      notes="仅追加：应用账号只授予 INSERT/SELECT；按月归档分区由运维另行评估。")

# 外部（框架已有）表，用于关系与图示
EXTERNAL = {
    "sys_user": "平台用户（continew-system）",
}
