# -*- coding: utf-8 -*-
"""由 schema_def.py 生成：数据字典、DDL 草案、Mermaid ER、表结构图/ER 图（SVG+PNG）。

用法：python build.py   （需 Windows Edge 用于 SVG→PNG；仅改文档可加 --no-png）
"""
import html, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import schema_def as S

OUT = HERE.parent                # 02-数据库设计
ATT = OUT / "附件"
ATT.mkdir(exist_ok=True)
NO_PNG = "--no-png" in sys.argv
TBL = {t["name"]: t for t in S.TABLES}

# ───────────── 通用列 ─────────────
def full_cols(t):
    pre = [S.c("id", "bigint", "ID", "pk"), S.c("tenant_id", "bigint", "租户ID", "nn", "d=0")]
    if t["kind"] == "full":
        post = [S.c("create_user", "bigint", "创建人", "nn"), S.c("create_time", "datetime", "创建时间", "nn"),
                S.c("update_user", "bigint", "修改人"), S.c("update_time", "datetime", "修改时间"),
                S.c("deleted", "bigint", "是否已删除（0：否；id：是）", "nn", "d=0")]
    else:
        post = [S.c("create_user", "bigint", "创建人", "nn"), S.c("create_time", "datetime", "创建时间", "nn")]
    return pre + t["cols"] + post

def flag(col, prefix):
    for f in col["flags"]:
        if f.startswith(prefix):
            return f[len(prefix):]
    return None

def default_sql(col):
    d = flag(col, "d=")
    if d is None:
        return None
    return ("b'%s'" % d) if col["type"] == "bit(1)" else d

def base_type(typ):
    return typ.replace(" UNSIGNED", "").strip()

def esc_sql(s):
    return s.replace("'", "''")

# ───────────── DDL ─────────────
def need_tenant_idx(t):
    return not any(cs[0] == "tenant_id" for _, cs in t["uniques"] + t["indexes"])

def ddl(t):
    cols = full_cols(t)
    lines = []
    for col in cols:
        n = col["name"]
        if n == "id":
            lines.append("    `id`          bigint       AUTO_INCREMENT              COMMENT 'ID'")
            continue
        parts = ["    `%s`" % n, col["type"]]
        d = default_sql(col)
        if "nn" in col["flags"]:
            parts.append("NOT NULL")
            if d is not None:
                parts.append("DEFAULT " + d)
        else:
            parts.append("DEFAULT NULL")
        parts.append("COMMENT '%s'" % esc_sql(col["comment"]))
        lines.append(" ".join(parts))
    lines.append("    PRIMARY KEY (`id`)")
    for name, cs in t["uniques"]:
        lines.append("    UNIQUE INDEX `%s`(%s)" % (name, ", ".join("`%s`" % c for c in cs)))
    if need_tenant_idx(t):
        lines.append("    INDEX `idx_tenant_id`(`tenant_id`)")
    for name, cs in t["indexes"]:
        lines.append("    INDEX `%s`(%s)" % (name, ", ".join("`%s`" % c for c in cs)))
    if t["kind"] == "full":
        for n in ("create_user", "update_user", "deleted"):
            lines.append("    INDEX `idx_%s`(`%s`)" % (n, n))
    return "CREATE TABLE IF NOT EXISTS `%s` (\n%s\n) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='%s';\n" % (
        t["name"], ",\n".join(lines), esc_sql(t["cn"] + "表"))

def write_ddl():
    sql = ["-- liquibase formatted sql", "",
           "-- changeset chronic:1", "-- comment 慢病管理一期表结构（MySQL）"]
    for dk, dn in S.DOMAINS.items():
        sql.append("\n-- ───── %s %s ─────" % (dk, dn))
        for t in S.TABLES:
            if t["domain"] == dk:
                sql.append(ddl(t))
    body = "\n".join(sql) + "\n"
    (HERE / "ddl_mysql_draft.sql").write_text(body, encoding="utf-8")
    return body

def pg_type(typ):
    t = base_type(typ)
    if t == "bigint":
        return "int8"
    if t == "int":
        return "int4"
    if t == "tinyint":
        return "int2"
    if t == "bit(1)":
        return "bool"
    if t == "datetime":
        return "timestamp"
    if t == "json":
        return "jsonb"
    if t.startswith("decimal"):
        return t.replace("decimal", "numeric", 1)
    return t

def pg_default_sql(col):
    d = flag(col, "d=")
    if d is None:
        return None
    if col["type"] == "bit(1)":
        return "true" if d == "1" else "false"
    return d

def pg_idx_name(table_name, idx_name):
    # PostgreSQL 索引名在同一 schema 下全局唯一，带表名避免跨表同名冲突
    short = table_name[3:] if table_name.startswith("cd_") else table_name
    for prefix in ("uk_", "idx_"):
        if idx_name.startswith(prefix):
            return "%s%s_%s" % (prefix, short, idx_name[len(prefix):])
    return "%s_%s" % (short, idx_name)

def ddl_pg(t):
    cols = full_cols(t)
    lines = []
    for col in cols:
        n = col["name"]
        if n == "id":
            lines.append('    "id" int8 NOT NULL')
            continue
        parts = ['    "%s"' % n, pg_type(col["type"])]
        d = pg_default_sql(col)
        if "nn" in col["flags"]:
            parts.append("NOT NULL")
            if d is not None:
                parts.append("DEFAULT " + d)
        else:
            parts.append("DEFAULT NULL")
        lines.append(" ".join(parts))
    lines.append('    PRIMARY KEY ("id")')
    out = ['CREATE TABLE IF NOT EXISTS "%s" (\n%s\n);' % (t["name"], ",\n".join(lines))]
    for name, cs in t["uniques"]:
        out.append('CREATE UNIQUE INDEX IF NOT EXISTS "%s" ON "%s" (%s);' % (
            pg_idx_name(t["name"], name), t["name"], ", ".join('"%s"' % c for c in cs)))
    if need_tenant_idx(t):
        out.append('CREATE INDEX IF NOT EXISTS "%s" ON "%s" ("tenant_id");' % (
            pg_idx_name(t["name"], "idx_tenant_id"), t["name"]))
    for name, cs in t["indexes"]:
        out.append('CREATE INDEX IF NOT EXISTS "%s" ON "%s" (%s);' % (
            pg_idx_name(t["name"], name), t["name"], ", ".join('"%s"' % c for c in cs)))
    if t["kind"] == "full":
        for n in ("create_user", "update_user", "deleted"):
            out.append('CREATE INDEX IF NOT EXISTS "%s" ON "%s" ("%s");' % (
                pg_idx_name(t["name"], "idx_" + n), t["name"], n))
    for col in cols:
        out.append('COMMENT ON COLUMN "%s"."%s" IS \'%s\';' % (
            t["name"], col["name"], esc_sql(col["comment"])))
    out.append('COMMENT ON TABLE "%s" IS \'%s\';' % (t["name"], esc_sql(t["cn"] + "表")))
    return "\n".join(out) + "\n"

def write_ddl_pg():
    sql = ["-- liquibase formatted sql", "",
           "-- changeset chronic:1", "-- comment 慢病管理一期表结构（PostgreSQL）"]
    for dk, dn in S.DOMAINS.items():
        sql.append("\n-- ───── %s %s ─────" % (dk, dn))
        for t in S.TABLES:
            if t["domain"] == dk:
                sql.append(ddl_pg(t))
    body = "\n".join(sql) + "\n"
    (HERE / "ddl_postgresql_draft.sql").write_text(body, encoding="utf-8")
    return body

# ───────────── 数据字典 ─────────────
def keymark(t, col):
    marks = []
    if col["name"] == "id":
        marks.append("PK")
    if flag(col, "fk="):
        marks.append("FK→" + flag(col, "fk="))
    uq = None
    for name, cs in t["uniques"]:
        real = [x for x in cs if x not in ("tenant_id", "deleted")]
        if col["name"] in real:
            if len(real) == 1:
                uq = "UQ"
                break
            uq = "UQ*"
    if uq:
        marks.append(uq)
    return " ".join(marks)

def write_dict():
    L = ["---", "title: 一期数据字典", "status: 草案待评审", "tags:", "  - 慢病项目", "  - 数据库设计", "  - 数据字典",
         "updated: 2026-12-08", "---", "", "# 一期数据字典", "",
         "> [!note] 说明",
         "> 本文件由 `源/build.py` 从 `源/schema_def.py` 自动生成，请改源文件后重新生成，不要手改。",
         "> 所有表均含 `id`、`tenant_id`；`full` 类表另含 `create_user/create_time/update_user/update_time/deleted`，`append` 类表（只追加）仅含 `create_user/create_time`。",
         "> 枚举值写在字段说明中，后续落地为 Java 枚举，必要时再上 `sys_dict`。", "",
         "## 表清单", "", "| 域 | 表 | 中文名 | 类型 | 对应需求 | 列数 |", "| --- | --- | --- | --- | --- | --- |"]
    for t in S.TABLES:
        L.append("| %s | `%s` | %s | %s | %s | %d |" % (S.DOMAINS[t["domain"]], t["name"], t["cn"],
                 "全量" if t["kind"] == "full" else "只追加", t["req"], len(full_cols(t))))
    for dk, dn in S.DOMAINS.items():
        L += ["", "## %s %s" % (dk, dn)]
        for t in S.TABLES:
            if t["domain"] != dk:
                continue
            L += ["", "### `%s` %s" % (t["name"], t["cn"]), "", t["purpose"], "",
                  "- 对应需求：%s" % t["req"], "- 类型：%s" % ("全量（BaseDO + tenant_id）" if t["kind"] == "full" else "只追加（create_* + tenant_id）")]
            if t["notes"]:
                L.append("- 设计要点：%s" % t["notes"])
            L += ["", "| 字段 | 类型 | 必填 | 默认 | 键 | 说明 |", "| --- | --- | --- | --- | --- | --- |"]
            for col in full_cols(t):
                d = default_sql(col)
                L.append("| `%s` | %s | %s | %s | %s | %s |" % (
                    col["name"], col["type"], "是" if ("nn" in col["flags"] or col["name"] == "id") else "否",
                    d if d is not None else "", keymark(t, col), col["comment"].replace("|", "/")))
            idx = ["`%s`(%s)%s" % (n, ", ".join(cs), "（唯一）") for n, cs in t["uniques"]]
            idx += ["`%s`(%s)" % (n, ", ".join(cs)) for n, cs in t["indexes"]]
            L += ["", "索引：" + "；".join((["`idx_tenant_id`(tenant_id)"] if need_tenant_idx(t) else []) + idx)]
    (OUT / "数据字典.md").write_text("\n".join(L) + "\n", encoding="utf-8")

# ───────────── Mermaid ER ─────────────
REL = [
    ("cd_resident", "||--o{", "cd_resident_contact", "联系人/代理人"),
    ("cd_resident", "||--o{", "cd_resident_dup_suspect", "疑似重复(A/B)"),
    ("cd_resident", "||--o{", "cd_consent", "处理依据"),
    ("cd_resident", "||--o{", "cd_resident_account", "居民端账号"),
    ("cd_resident_contact", "|o--o{", "cd_resident_account", "代理人账号"),
    ("cd_resident", "||--o{", "cd_enrollment", "病种纳管"),
    ("cd_team", "||--o{", "cd_team_member", "成员"),
    ("cd_team", "|o--o{", "cd_enrollment", "归属"),
    ("cd_rule_version", "|o--o{", "cd_enrollment", "适用规则"),
    ("cd_enrollment", "||--o{", "cd_enrollment_event", "事件历史"),
    ("cd_enrollment", "||--o{", "cd_handover", "责任交接"),
    ("cd_enrollment", "||--o{", "cd_task", "任务"),
    ("cd_rule_version", "|o--o{", "cd_task", "生成规则"),
    ("cd_task", "||--o{", "cd_task_log", "动作历史"),
    ("cd_resident", "||--o{", "cd_service_record", "服务接触"),
    ("cd_task", "|o--o{", "cd_service_record", "完成依据"),
    ("cd_service_record", "||--o{", "cd_service_item", "分病种"),
    ("cd_enrollment", "||--o{", "cd_service_item", "纳管"),
    ("cd_service_item", "||--o{", "cd_service_measure", "指标"),
    ("cd_service_item", "||--o{", "cd_archive_record", "归档"),
    ("cd_archive_record", "|o--o|", "cd_archive_record", "更正版本"),
    ("cd_archive_record", "||--o{", "cd_archive_log", "核对历史"),
    ("cd_enrollment", "||--o{", "cd_abnormal", "异常"),
    ("cd_service_item", "|o--o{", "cd_abnormal", "发现于"),
    ("cd_abnormal", "||--o{", "cd_task", "复访任务(source_ref)"),
    ("cd_abnormal", "|o--o{", "cd_referral", "转诊"),
    ("cd_enrollment", "||--o{", "cd_referral", "转诊"),
    ("cd_referral", "||--o{", "cd_task", "追踪/接续任务(source_ref)"),
    ("cd_referral", "||--o{", "cd_referral_follow", "追踪动作"),
    ("cd_rule_version", "||--o{", "cd_stat_batch", "口径"),
    ("cd_stat_batch", "||--o{", "cd_stat_batch_item", "明细"),
    ("cd_resident", "|o--o{", "cd_access_grant", "授权"),
    ("sys_user", "||--o{", "cd_team_member", "账号"),
    ("sys_user", "||--o{", "cd_access_grant", "被授权"),
    ("sys_user", "||--o{", "cd_audit_log", "操作者(逻辑)"),
]

def fill_rel():
    have = {frozenset([a, b]) for a, _, b, _ in REL}
    for a, ac, b, bc in refs():
        if b == "sys_user" or a == b or frozenset([a, b]) in have:
            continue
        col = [c for c in full_cols(TBL[a]) if c["name"] == ac][0]
        REL.append((b, "||--o{" if "nn" in col["flags"] else "|o--o{", a, "引用:" + ac))
        have.add(frozenset([a, b]))

def mm_type(typ):
    return re.sub(r"\(.*\)", "", base_type(typ)).strip().split()[0]

def mm_entity(name, cols):
    out = ["    %s {" % name]
    for col in cols:
        key = "PK" if col["name"] == "id" else ("FK" if flag(col, "fk=") else "")
        out.append("        %s %s%s" % (mm_type(col["type"]), col["name"], (" " + key) if key else ""))
    out.append("    }")
    return out

def mermaid(domain=None):
    names = [t["name"] for t in S.TABLES if domain is None or t["domain"] == domain]
    rels = [r for r in REL if (domain is None) or (r[0] in names or r[2] in names)]
    ents = set(names)
    for r in rels:
        ents.update([r[0], r[2]])
    L = ["erDiagram"]
    for e in sorted(ents, key=lambda x: (x not in names, x)):
        if e == "sys_user":
            L += ["    sys_user {", "        bigint id PK", "    }"]
        elif e in names:
            t = TBL[e]
            cols = [c for c in full_cols(t) if c["name"] in t["show"]]
            L += mm_entity(e, cols)
        else:
            L += ["    %s {" % e, "        bigint id PK", "    }"]
    for a, card, b, lab in rels:
        L.append('    %s %s %s : "%s"' % (a, card, b, lab))
    return "\n".join(L)

# ───────────── SVG 通用 ─────────────
PAPER, PAPER2, INK, MUTED, SOFT = "#f5f5f5", "#ececec", "#2d3142", "#4f5d75", "#5a6580"
RULE, RULE_SOLID, ACCENT, ACCENT_TINT, LINK = "rgba(45,49,66,0.12)", "#bfc0c0", "#bf4520", "rgba(191,69,32,0.08)", "#2e5aa8"
SANS = "Geist, 'Microsoft YaHei', 'PingFang SC', system-ui, sans-serif"
MONO = "'Geist Mono', Consolas, ui-monospace, monospace"
E = html.escape

def rounded(points, r=6):
    d = "M%g,%g" % points[0]
    for i in range(1, len(points) - 1):
        (x0, y0), (x1, y1), (x2, y2) = points[i - 1], points[i], points[i + 1]
        def unit(ax, ay, bx, by):
            dx, dy = bx - ax, by - ay
            l = max((dx * dx + dy * dy) ** 0.5, 1e-6)
            return dx / l, dy / l
        ux, uy = unit(x1, y1, x0, y0)
        vx, vy = unit(x1, y1, x2, y2)
        rr = min(r, abs(x1 - x0) + abs(y1 - y0), abs(x2 - x1) + abs(y2 - y1)) / 1.0
        rr = min(rr, r)
        d += " L%g,%g Q%g,%g %g,%g" % (x1 + ux * rr, y1 + uy * rr, x1, y1, x1 + vx * rr, y1 + vy * rr)
    d += " L%g,%g" % points[-1]
    return d

def svg_head(w, h, title):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" font-family="%s">'
            '<title>%s</title>'
            '<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            '<path d="M1,1 L9,5 L1,9" fill="none" stroke="%s" stroke-width="1.4"/></marker>'
            '<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="0.9" fill="%s" fill-opacity="0.35"/></pattern></defs>'
            '<rect width="100%%" height="100%%" fill="%s"/><rect width="100%%" height="100%%" fill="url(#dots)"/>'
            % (w, h, w, h, SANS.replace('"', "'"), E(title), MUTED, RULE_SOLID, PAPER))

def text(x, y, s, size=12, fill=INK, weight=400, family=None, anchor="start", extra=""):
    return '<text x="%g" y="%g" font-size="%g" fill="%s" font-weight="%s" font-family="%s" text-anchor="%s" %s>%s</text>' % (
        x, y, size, fill, weight, (family or SANS).replace('"', "'"), anchor, extra, E(s))

def chip(x, y, label, fill=INK):
    w = 22 if len(label) <= 2 else 28
    return ('<rect x="%g" y="%g" width="%d" height="12" rx="2" fill="none" stroke="%s" stroke-width="0.8"/>' % (x, y, w, fill)
            + text(x + w / 2, y + 9, label, 7.5, fill, 600, MONO, "middle"))

# ───────────── 表结构图（db-schema 风格） ─────────────
TW, HH, RH = 340, 44, 24

def shown_cols(t):
    allc = {c["name"]: c for c in full_cols(t)}
    return [allc[n] for n in t["show"]], len(allc) - len(t["show"])

def table_height(t):
    rows, more = shown_cols(t)
    h = HH + RH * len(rows) + (RH if more > 0 else 0)
    idx = (t["uniques"] + t["indexes"])[:3]
    if idx:
        h += 8 + 16 + 14 * len(idx) + 8
    return h

def draw_table(t, x, y, dim=False):
    rows, more = shown_cols(t)
    h = table_height(t)
    o = ['<g>']
    o.append('<rect x="%g" y="%g" width="%d" height="%d" rx="6" fill="%s" stroke="%s" stroke-width="1"/>' % (x, y, TW, h, PAPER, INK))
    o.append('<path d="M%g,%g H%g" stroke="%s" stroke-width="0.8"/>' % (x, y + HH, x + TW, RULE_SOLID))
    o.append(text(x + 12, y + 18, t["name"], 12, INK, 600, MONO))
    o.append('<rect x="%g" y="%g" width="40" height="13" rx="2" fill="none" stroke="%s" stroke-width="0.8"/>' % (x + TW - 52, y + 8, SOFT))
    o.append(text(x + TW - 32, y + 17.5, "APPEND" if t["kind"] == "append" else "TABLE", 7, SOFT, 500, MONO, "middle", 'letter-spacing="0.8"'))
    o.append(text(x + 12, y + 34, t["cn"], 10.5, SOFT))
    ry = y + HH
    for i, col in enumerate(rows):
        if i % 2 == 1:
            o.append('<rect x="%g" y="%g" width="%d" height="%d" fill="%s" fill-opacity="0.04"/>' % (x + 1, ry, TW - 2, RH, INK))
        cy = ry + 16
        o.append(text(x + 12, cy, col["name"], 11.5, INK, 500))
        kms = keymark(t, col).split()
        cx = x + 176
        for lab in ("PK" if col["name"] == "id" else None, "FK" if flag(col, "fk=") else None,
                    "UQ" if "UQ" in kms else ("UQ*" if "UQ*" in kms else None)):
            if lab:
                o.append(chip(cx, ry + 6, lab, LINK if lab == "FK" else INK))
                cx += (26 if len(lab) <= 2 else 32)
        o.append(text(x + TW - 12, cy, base_type(col["type"]), 9, MUTED, 400, MONO, "end"))
        ry += RH
    if more > 0:
        o.append(text(x + 12, ry + 16, "+ %d more columns" % more, 9, MUTED, 400, MONO))
        ry += RH
    idx = (t["uniques"] + t["indexes"])[:3]
    if idx:
        o.append('<path d="M%g,%g H%g" stroke="%s" stroke-width="0.8"/>' % (x, ry + 2, x + TW, RULE_SOLID))
        o.append(text(x + 12, ry + 18, "INDEXES", 8, SOFT, 500, MONO, "start", 'letter-spacing="1.4"'))
        yy = ry + 32
        for n, cs in idx:
            o.append(text(x + 12, yy, "%s%s" % ("uq " if (n, cs) in t["uniques"] else "", n), 9, MUTED, 400, MONO))
            yy += 14
    o.append('</g>')
    return "\n".join(o)

def row_y(t, y, colname):
    names = [c["name"] for c in shown_cols(t)[0]]
    return y + HH + names.index(colname) * RH + RH / 2

def schema_diagram(key, title, layout, edges, caption):
    """layout: {table: (col,row)}；edges: [(src,col,dst,col)]"""
    GAP, MX, MY, VG = 130, 64, 76, 44
    ncol = max(c for c, _ in layout.values()) + 1
    pos = {}
    colh = {}
    for name, (c, r) in sorted(layout.items(), key=lambda kv: (kv[1][0], kv[1][1])):
        y = colh.get(c, MY)
        pos[name] = (MX + c * (TW + GAP), y)
        colh[c] = y + table_height(TBL[name]) + VG
    W = MX * 2 + ncol * TW + (ncol - 1) * GAP
    H = max(colh.values()) + 40
    out = [svg_head(W, H, title)]
    out.append(text(MX, 34, title, 20, INK, 400, "'Instrument Serif', Georgia, 'Songti SC', serif"))
    out.append(text(MX, 54, caption, 10, SOFT, 400, MONO))
    # 连线先画（表在上层遮挡）
    ports = {}
    def port(tn, side, cn):
        k = (tn, side, cn)
        ports[k] = ports.get(k, 0) + 1
        return ports[k] - 1
    chan = {}
    def bump(c):
        chan[c] = chan.get(c, 0) + 1
        return chan[c] - 1
    # 统计同一端口数量以便偏移
    counts = {}
    for s, sc, d, dc in edges:
        sx, sy = pos[s]; dx, dy = pos[d]
        sc_col, dc_col = layout[s][0], layout[d][0]
        sside = "R" if (dc_col >= sc_col) else "L"
        dside = "L" if (dc_col > sc_col) else ("R" if dc_col < sc_col else "R")
        if s == d or dc_col == sc_col:
            sside = dside = "R" if s == d else "L"
        counts[(s, sside, sc)] = counts.get((s, sside, sc), 0) + 1
        counts[(d, dside, dc)] = counts.get((d, dside, dc), 0) + 1
    seen = {}
    def off(k):
        n = counts[k]; i = seen.get(k, 0); seen[k] = i + 1
        return (i - (n - 1) / 2.0) * 11
    labels = []
    for s, sc, d, dc in edges:
        st, dt = TBL[s], TBL[d]
        sx, sy = pos[s]; dx, dy = pos[d]
        scc, dcc = layout[s][0], layout[d][0]
        sside = "R" if dcc >= scc else "L"
        dside = "L" if dcc > scc else ("R" if dcc < scc else "R")
        if s == d or dcc == scc:
            sside = dside = "R" if s == d else "L"
        y1 = row_y(st, sy, sc) + off((s, sside, sc))
        y2 = row_y(dt, dy, dc) + off((d, dside, dc))
        x1 = sx + TW if sside == "R" else sx
        x2 = dx + TW if dside == "R" else dx
        if s == d or dcc == scc:
            if s == d:
                ox = sx + TW + 24 + bump(("same", scc)) * 14
            else:
                ox = min(sx, dx) - 24 - bump(("same", scc)) * 14
            pts = [(x1, y1), (ox, y1), (ox, y2), (x2, y2)]
            lx, ly = ox, (y1 + y2) / 2
        else:
            c = min(scc, dcc)
            mid = MX + (c + 1) * TW + c * GAP + GAP / 2 + (bump(("ch", c)) - 1) * 12
            pts = [(x1, y1), (mid, y1), (mid, y2), (x2, y2)]
            lx, ly = mid, (y1 + y2) / 2
        out.append('<circle cx="%g" cy="%g" r="2.6" fill="%s"/>' % (x1, y1, MUTED))
        out.append('<path d="%s" fill="none" stroke="%s" stroke-width="1.2" marker-end="url(#arr)"/>' % (rounded(pts), MUTED))
        fkcol = [c for c in full_cols(st) if c["name"] == sc][0]
        labels.append((lx, ly, "N:1" if "nn" in fkcol["flags"] else "N:0..1"))
    for tname, (px, py) in pos.items():
        out.append(draw_table(TBL[tname], px, py))
    for lx, ly, lab in labels:
        out.append('<rect x="%g" y="%g" width="%g" height="13" rx="2" fill="%s"/>' % (lx - (4 + len(lab) * 2.6), ly - 8, 8 + len(lab) * 5.2, PAPER))
        out.append(text(lx, ly + 2, lab, 8, SOFT, 400, MONO, "middle"))
    out.append(text(MX, H - 16, "逻辑外键（项目惯例不建物理 FK）· 仅展示关键列，完整列见数据字典 · FK 蓝色 · UQ* = 复合唯一键成员 · N:0..1 = 可空外键", 9, SOFT, 400, MONO))
    out.append("</svg>")
    path = ATT / (key + ".svg")
    path.write_text("\n".join(out), encoding="utf-8")
    return path, W, H

# ───────────── ER 总览（实体级） ─────────────
ER_W, ER_H = 250, 0
def er_box(x, y, name, cn, fields, focal=False):
    h = 44 + 17 * len(fields) + 12
    o = []
    o.append('<rect x="%g" y="%g" width="%d" height="%d" rx="6" fill="%s" stroke="%s" stroke-width="%s"/>' % (
        x, y, ER_W, h, ACCENT_TINT if focal else PAPER, ACCENT if focal else INK, "1.6" if focal else "1"))
    o.append('<path d="M%g,%g H%g" stroke="%s" stroke-width="0.8"/>' % (x, y + 40, x + ER_W, RULE_SOLID))
    o.append(text(x + 12, y + 16, "ENTITY", 7.5, SOFT, 500, MONO, "start", 'letter-spacing="1.4"'))
    o.append(text(x + 12, y + 32, cn, 13, INK, 600))
    o.append(text(x + ER_W - 12, y + 32, name, 9, MUTED, 400, MONO, "end"))
    for i, f in enumerate(fields):
        o.append(text(x + 12, y + 58 + i * 17, f, 10, INK, 400, MONO))
    return "\n".join(o), h

def er_overview():
    ents = {
        "cd_resident": ("居民", ["# id", "archive_no", "name · birth_date", "id_card_hash", "verify_status"], False),
        "cd_team": ("随访团队", ["# id", "name", "leader_user_id", "status"], False),
        "cd_enrollment": ("病种纳管关系", ["# id", "→ resident_id", "disease_type · cycle_no", "→ team_id · owner_user_id", "status · archive_mode"], True),
        "cd_task": ("随访任务", ["# id", "→ enrollment_id", "task_type · plan_key", "original_due_date", "current_due_date · status"], False),
        "cd_service_item": ("服务记录（接触+分病种）", ["# id（分病种记录）", "→ record_id（服务接触）", "→ enrollment_id", "service_type · form_mode", "item_status · result_code"], False),
        "cd_abnormal": ("异常事件", ["# id", "→ enrollment_id", "→ source_item_id", "abnormal_type · is_critical", "status · revisit_due_date"], False),
        "cd_referral": ("转诊追踪", ["# id", "→ enrollment_id · → abnormal_id", "issue_status", "receive_status", "follow_status · follow_due_date"], False),
        "cd_archive_record": ("归档状态", ["# id", "→ item_id · version_no", "status", "receipt_ref · supersedes_id"], False),
    }
    X0, GX, Y0, GY = 40, 110, 90, 70
    grid = {"cd_team": (1, 0), "cd_resident": (0, 1), "cd_enrollment": (1, 1), "cd_abnormal": (2, 1), "cd_referral": (3, 1),
            "cd_task": (1, 2), "cd_service_item": (2, 2), "cd_archive_record": (3, 2)}
    boxes, pos, hh = [], {}, {}
    rowh = {}
    for n, (c, r) in grid.items():
        hh[n] = 44 + 17 * len(ents[n][1]) + 12
        rowh[r] = max(rowh.get(r, 0), hh[n])
    rowy = {0: Y0, 1: Y0 + rowh[0] + GY, 2: Y0 + rowh[0] + GY + rowh[1] + GY + 20}
    for n, (c, r) in grid.items():
        pos[n] = (X0 + c * (ER_W + GX), rowy[r])
    W = X0 * 2 + 4 * ER_W + 3 * GX
    H = rowy[2] + rowh[2] + 70
    o = [svg_head(W, H, "一期核心实体关系（概念级 ER）")]
    o.append(text(X0, 34, "一期核心实体关系", 20, INK, 400, "'Instrument Serif', Georgia, 'Songti SC', serif"))
    o.append(text(X0, 54, "ER · 实体级 · 8 个核心实体（其余支撑表见表结构图）", 10, SOFT, 400, MONO))
    def A(n, side, f=0.5):
        x, y = pos[n]; h = hh[n]
        return {"L": (x, y + 44 + f * (h - 44)), "R": (x + ER_W, y + 44 + f * (h - 44)),
                "T": (x + f * ER_W, y), "B": (x + f * ER_W, y + h)}[side]
    lines = []
    def edge(pts, c1, c2, label, lp=None):
        lines.append('<path d="%s" fill="none" stroke="%s" stroke-width="1.3"/>' % (rounded(pts, 8), MUTED))
        (x0, y0), (x1, y1) = pts[0], pts[-1]
        def card(px, py, qx, qy, s):
            dx, dy = qx - px, qy - py
            l = max((dx * dx + dy * dy) ** .5, 1)
            return text(px + dx / l * 12 + (7 if abs(dy) > abs(dx) else 0), py + dy / l * 12 + (3 if abs(dx) >= abs(dy) else 8), s, 9, INK, 600, MONO, "middle")
        lines.append(card(x0, y0, pts[1][0], pts[1][1], c1))
        lines.append(card(x1, y1, pts[-2][0], pts[-2][1], c2))
        if label:
            lx, ly = lp
            lines.append('<rect x="%g" y="%g" width="%d" height="13" rx="2" fill="%s"/>' % (lx - len(label) * 5.2, ly - 10, len(label) * 10.4, PAPER))
            lines.append(text(lx, ly, label, 9, SOFT, 400, SANS, "middle"))
    # 居民 1—N 纳管
    a, b = A("cd_resident", "R"), A("cd_enrollment", "L")
    edge([a, b], "1", "N", "病种纳管", ((a[0] + b[0]) / 2, a[1] - 6))
    # 团队 1—N 纳管
    a, b = A("cd_team", "B", .5), A("cd_enrollment", "T", .5)
    edge([a, b], "1", "N", "归属", (a[0] + 24, (a[1] + b[1]) / 2 + 3))
    # 纳管 1—N 任务
    a, b = A("cd_enrollment", "B", .3), A("cd_task", "T", .3)
    edge([a, b], "1", "N", "任务", (a[0] + 20, (a[1] + b[1]) / 2 + 3))
    # 纳管 1—N 异常
    a, b = A("cd_enrollment", "R", .3), A("cd_abnormal", "L", .3)
    edge([a, b], "1", "N", "异常", ((a[0] + b[0]) / 2, a[1] - 6))
    # 异常 0..1—N 转诊
    a, b = A("cd_abnormal", "R", .3), A("cd_referral", "L", .3)
    edge([a, b], "0..1", "N", "转诊", ((a[0] + b[0]) / 2, a[1] - 6))
    # 任务 0..1—N 服务记录
    a, b = A("cd_task", "R", .5), A("cd_service_item", "L", .5)
    edge([a, b], "0..1", "N", "完成依据", ((a[0] + b[0]) / 2, a[1] - 6))
    # 服务记录 1—N 归档
    a, b = A("cd_service_item", "R", .5), A("cd_archive_record", "L", .5)
    edge([a, b], "1", "N", "归档", ((a[0] + b[0]) / 2, a[1] - 6))
    # 服务记录 0..1—N 异常（发现于）
    a, b = A("cd_service_item", "T", .5), A("cd_abnormal", "B", .5)
    edge([a, b], "0..1", "N", "发现于", (a[0] + 26, (a[1] + b[1]) / 2 + 3))
    # 纳管 1—N 服务记录
    a = A("cd_enrollment", "B", .8)
    sx = pos["cd_service_item"][0] + 60
    b = (sx, pos["cd_service_item"][1])
    gap_y = pos["cd_enrollment"][1] + hh["cd_enrollment"] + GY / 2 + 14
    edge([a, (a[0], gap_y), (sx, gap_y), b], "1", "N", "分病种记录", ((a[0] + sx) / 2, gap_y - 6))
    for n, (c, r) in grid.items():
        s, _ = er_box(*pos[n], n, ents[n][0], ents[n][1], ents[n][2])
        boxes.append(s)
    o += lines + boxes
    o.append(text(X0, H - 20, "1 = 一；N = 多；0..1 = 零或一。强调色 = 聚合根。服务记录实体合并画出 cd_service_record（接触）与 cd_service_item（分病种）；规则版本、团队成员、统计、授权、审计等见表结构图。", 9, SOFT, 400, SANS))
    o.append("</svg>")
    p = ATT / "ER-核心实体.svg"
    p.write_text("\n".join(o), encoding="utf-8")
    return p, W, H

# ───────────── PNG ─────────────
def to_png(svg, w, h):
    if NO_PNG:
        return
    edge = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    tmp = Path(tempfile.mkdtemp(prefix="cd_diag_"))
    src = tmp / "d.svg"
    shutil.copy(svg, src)
    out = tmp / "d.png"
    subprocess.run([edge, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                    "--window-size=%d,%d" % (w, h + 20), "--screenshot=" + str(out), src.as_uri()],
                   check=True, capture_output=True, timeout=120)
    shutil.copy(out, svg.with_suffix(".png"))
    shutil.rmtree(tmp, ignore_errors=True)

DIAGRAMS = [
    ("表结构-A-居民与合规", "A 居民与合规",
     {"cd_resident_contact": (0, 0), "cd_resident_account": (0, 1), "cd_resident": (1, 0), "cd_resident_dup_suspect": (2, 0), "cd_consent": (2, 1)},
     [("cd_resident_contact", "resident_id", "cd_resident", "id"),
      ("cd_resident_account", "resident_id", "cd_resident", "id"),
      ("cd_resident_account", "contact_id", "cd_resident_contact", "id"),
      ("cd_resident_dup_suspect", "resident_id_a", "cd_resident", "id"),
      ("cd_resident_dup_suspect", "resident_id_b", "cd_resident", "id"),
      ("cd_consent", "resident_id", "cd_resident", "id")],
     "cd_resident 为居民主档；联系人、疑似重复、处理依据均以 resident_id 逻辑关联"),
    ("表结构-B-纳管与责任", "B 纳管与责任",
     {"cd_team": (0, 0), "cd_team_member": (0, 1), "cd_enrollment": (1, 0), "cd_enrollment_event": (2, 0), "cd_handover": (2, 1)},
     [("cd_team_member", "team_id", "cd_team", "id"), ("cd_enrollment", "team_id", "cd_team", "id"),
      ("cd_enrollment_event", "enrollment_id", "cd_enrollment", "id"), ("cd_handover", "enrollment_id", "cd_enrollment", "id")],
     "cd_enrollment 为聚合根；状态与责任变化写入 cd_enrollment_event（只追加）"),
    ("表结构-C-任务与规则", "C 任务与规则",
     {"cd_rule_version": (0, 0), "cd_task": (1, 0), "cd_task_log": (2, 0)},
     [("cd_task", "rule_version_id", "cd_rule_version", "id"), ("cd_task_log", "task_id", "cd_task", "id")],
     "uk_enrollment_type_plan 防重复生成；original_due_date 不可覆盖"),
    ("表结构-D1-服务记录", "D1 服务记录",
     {"cd_service_record": (0, 0), "cd_service_item": (1, 0), "cd_service_measure": (2, 0)},
     [("cd_service_item", "record_id", "cd_service_record", "id"), ("cd_service_measure", "item_id", "cd_service_item", "id")],
     "一次接触 → 按病种/服务类型分别登记 → 指标分状态保存"),
    ("表结构-D2-归档与核对", "D2 归档与核对",
     {"cd_service_item": (0, 0), "cd_archive_record": (1, 0), "cd_archive_log": (2, 0)},
     [("cd_archive_record", "item_id", "cd_service_item", "id"), ("cd_archive_record", "supersedes_id", "cd_archive_record", "id"),
      ("cd_archive_log", "archive_id", "cd_archive_record", "id")],
     "本地保存不等于已归档；更正以新版本关联旧版本（supersedes_id）"),
    ("表结构-E-异常与转诊", "E 异常与转诊",
     {"cd_abnormal": (0, 0), "cd_referral": (1, 0), "cd_referral_follow": (2, 0)},
     [("cd_referral", "abnormal_id", "cd_abnormal", "id"), ("cd_referral_follow", "referral_id", "cd_referral", "id")],
     "发出 / 对端接诊 / 基层跟进 / 下转签收 分状态记录，不共用一个闭环标记"),
    ("表结构-F-统计与审计", "F 统计与审计",
     {"cd_stat_batch": (0, 0), "cd_stat_batch_item": (1, 0), "cd_access_grant": (2, 0), "cd_audit_log": (2, 1)},
     [("cd_stat_batch_item", "batch_id", "cd_stat_batch", "id")],
     "统计批次固化口径；授权与审计以 resident_id / user_id 逻辑关联，不建物理外键"),
]


# ───────────── 完整表结构与关系（全列） ─────────────
def refs():
    out = []
    for t in S.TABLES:
        for col in full_cols(t):
            fk = flag(col, "fk=")
            if fk:
                tt, tc = fk.split(".")
                out.append((t["name"], col["name"], tt, tc))
    return out

def mm_full_entity(t):
    out = ["    %s {" % t["name"]]
    for col in full_cols(t):
        key = "PK" if col["name"] == "id" else ("FK" if flag(col, "fk=") else "")
        cm = col["comment"].replace('"', "").replace("'", "")
        out.append('        %s %s%s "%s"' % (mm_type(col["type"]), col["name"], (" " + key) if key else "", cm))
    out.append("    }")
    return out

def mermaid_full_cols(domain):
    names = [t["name"] for t in S.TABLES if t["domain"] == domain]
    rels = [r for r in REL if r[0] in names or r[2] in names]
    ents = set(names)
    for r in rels:
        ents.update([r[0], r[2]])
    L = ["erDiagram"]
    for e in sorted(ents, key=lambda x: (x not in names, x)):
        if e in names:
            L += mm_full_entity(TBL[e])
        else:
            L += ["    %s {" % e, "        bigint id PK", "    }"]
    for a, card, b, lab in rels:
        L.append('    %s %s %s : "%s"' % (a, card, b, lab))
    return "\n".join(L)

def write_full():
    R = refs()
    L = ["---", "title: 完整表结构与关系", "status: 草案待评审", "tags:", "  - 慢病项目", "  - 数据库设计", "  - 表结构", "updated: 2026-12-08", "---", "",
         "# 完整表结构与关系", "",
         "> [!note] 说明",
         "> 图片只展示关键列；本文给出**全部列、全部索引、全部关系和每张表的完整 DDL**。由 `源/build.py` 从 `源/schema_def.py` 生成，请改源文件后重新生成。",
         "> 全部为**逻辑外键**（项目惯例不建物理 FK）；`sys_user` 是框架已有表。", "",
         "## 1. 关系总表（外键列 → 被引用表）", "",
         "| # | 子表（持有外键） | 外键列 | 父表 | 父表列 | 基数 | 说明 |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for i, (a, ac, b, bc) in enumerate(R, 1):
        col = [c for c in full_cols(TBL[a]) if c["name"] == ac][0]
        card = "N : 1" if "nn" in col["flags"] else "N : 0..1"
        L.append("| %d | `%s` | `%s` | `%s` | `%s` | %s | %s |" % (i, a, ac, b, bc, card, col["comment"].replace("|", "/")))
    L += ["", "共 %d 条逻辑外键。" % len(R), "", "## 2. 按域的全列 ER 图", "",
          "每个字段后的引号内为中文说明。关系线只画本域表及其直接关联表（关联表仅显示主键）。", ""]
    for dk, dn in S.DOMAINS.items():
        L += ["### %s %s" % (dk, dn), "", "```mermaid", mermaid_full_cols(dk), "```", ""]
    L += ["## 3. 逐表完整结构", ""]
    for dk, dn in S.DOMAINS.items():
        L += ["### %s %s" % (dk, dn), ""]
        for t in S.TABLES:
            if t["domain"] != dk:
                continue
            outs = [(ac, b, bc) for (a, ac, b, bc) in R if a == t["name"]]
            ins = [(a, ac, bc) for (a, ac, b, bc) in R if b == t["name"]]
            L += ["#### `%s` %s" % (t["name"], t["cn"]), "", t["purpose"], "",
                  "- 对应需求：%s" % t["req"],
                  "- 类型：%s，共 %d 列" % ("全量（BaseDO + tenant_id）" if t["kind"] == "full" else "只追加（create_* + tenant_id）", len(full_cols(t)))]
            if t["notes"]:
                L.append("- 设计要点：%s" % t["notes"])
            L += ["", "**字段**", "", "| # | 字段 | 类型 | 必填 | 默认 | 键 | 说明 |", "| --- | --- | --- | --- | --- | --- | --- |"]
            for i, col in enumerate(full_cols(t), 1):
                d = default_sql(col)
                L.append("| %d | `%s` | %s | %s | %s | %s | %s |" % (i, col["name"], col["type"],
                         "是" if ("nn" in col["flags"] or col["name"] == "id") else "否", d if d is not None else "",
                         keymark(t, col), col["comment"].replace("|", "/")))
            L += ["", "**索引**", "", "| 名称 | 类型 | 列 |", "| --- | --- | --- |", "| PRIMARY | 主键 | id |"]
            for n, cs in t["uniques"]:
                L.append("| `%s` | 唯一 | %s |" % (n, ", ".join(cs)))
            if need_tenant_idx(t):
                L.append("| `idx_tenant_id` | 普通 | tenant_id |")
            for n, cs in t["indexes"]:
                L.append("| `%s` | 普通 | %s |" % (n, ", ".join(cs)))
            if t["kind"] == "full":
                for n in ("create_user", "update_user", "deleted"):
                    L.append("| `idx_%s` | 普通 | %s |" % (n, n))
            L += ["", "**关系**", ""]
            if outs:
                L.append("- 引用（本表 → 父表）：" + "；".join("`%s` → `%s.%s`" % (ac, b, bc) for ac, b, bc in outs))
            else:
                L.append("- 引用：无")
            if ins:
                L.append("- 被引用（子表 → 本表）：" + "；".join("`%s.%s`" % (a, ac) for a, ac, bc in ins))
            else:
                L.append("- 被引用：无")
            L += ["", "> [!example]- 完整 DDL（点击展开）", "> ```sql"]
            L += ["> " + ln if ln else ">" for ln in ddl(t).rstrip("\n").split("\n")]
            L += ["> ```", ""]
    (OUT / "完整表结构与关系.md").write_text("\n".join(L) + "\n", encoding="utf-8")

# ───────────── 一致性自检 ─────────────
def check():
    issues = []
    for t in S.TABLES:
        cols = full_cols(t)
        names = [c["name"] for c in cols]
        if len(set(names)) != len(names):
            issues.append("重复列 %s" % t["name"])
        for n in t["show"]:
            if n not in names:
                issues.append("show 列不存在 %s.%s" % (t["name"], n))
        if len(t["show"]) > 9:
            issues.append("show 超过 9 列 %s" % t["name"])
        for n, cs in t["uniques"] + t["indexes"]:
            for x in cs:
                if x not in names:
                    issues.append("索引列不存在 %s.%s(%s)" % (t["name"], n, x))
        firsts = {cs[0] for _, cs in t["uniques"] + t["indexes"]} | {"tenant_id", "id"}
        if t["kind"] == "full":
            firsts |= {"create_user", "update_user", "deleted"}
        for c in cols:
            fk = flag(c, "fk=")
            if fk:
                tn, cn = fk.split(".")
                if tn != "sys_user" and (tn not in TBL or cn not in [x["name"] for x in full_cols(TBL[tn])]):
                    issues.append("外键目标不存在 %s.%s -> %s" % (t["name"], c["name"], fk))
                if tn != "sys_user" and c["name"] not in firsts and (t["name"], c["name"]) not in S.NO_INDEX_OK:
                    issues.append("外键列无索引 %s.%s" % (t["name"], c["name"]))
            if c["type"].startswith("tinyint") and c["name"] != "id" and "（" not in c["comment"]:
                issues.append("tinyint 无枚举说明 %s.%s" % (t["name"], c["name"]))
            if c["type"] == "bit(1)" and not c["name"].startswith("is_"):
                issues.append("bit 列无 is_ 前缀 %s.%s" % (t["name"], c["name"]))
            if "停用" in c["comment"]:
                issues.append("状态词应为禁用 %s.%s" % (t["name"], c["name"]))
        for n, cs in t["uniques"]:
            if t["kind"] == "full" and "deleted" not in cs:
                issues.append("full 表唯一键缺 deleted %s.%s" % (t["name"], n))
    fkpairs = {frozenset([a, b]) for a, ac, b, bc in refs() if b != "sys_user"}
    for a, card, b, lab in REL:
        if "sys_user" in (a, b) or "source_ref" in lab:
            continue
        if frozenset([a, b]) not in fkpairs and a != b:
            issues.append("REL 无对应 FK %s-%s" % (a, b))
    for a, ac, b, bc in refs():
        if b != "sys_user" and a != b and not any({x[0], x[2]} == {a, b} for x in REL):
            issues.append("FK 无 REL 边 %s->%s" % (a, b))
    print("CHECK: %d issue(s)" % len(issues))
    for i in issues:
        print("  -", i)
    return issues

# ───────────── 随图文档（避免手写后与源文件漂移） ─────────────
def fm(title, status, tags):
    return "---\ntitle: %s\nstatus: %s\ntags:\n%s\nupdated: 2026-12-08\n---\n\n" % (
        title, status, "\n".join("  - " + x for x in tags))

def write_er_md():
    parts = [fm("一期 ER 图", "草案待评审", ["慢病项目", "数据库设计", "ER图"]), "# 一期 ER 图\n",
             "> [!note] 说明\n> 图由 `源/schema_def.py` 生成，Mermaid 文本在 `源/mermaid_*.mmd`。Obsidian 内可直接渲染；所有关系均为**逻辑外键**（项目惯例不建物理 FK）。实体内仅列关键列，全部列见 [[完整表结构与关系]]。\n",
             "## 1. 核心实体关系（概念级）\n",
             "8 个核心实体：居民、团队、病种纳管关系（聚合根）、任务、服务记录（接触 + 分病种合并画出）、异常、转诊、归档。\n",
             "![[ER-核心实体.png]]\n", "SVG 版（可缩放）：[[ER-核心实体.svg]]\n",
             "读图要点：\n- **纳管关系是聚合根**：任务、异常、转诊、服务记录都挂在某居民的某病种纳管上，两病共管是两条独立纳管。\n- **任务完成 ≠ 正式归档**：任务与归档状态分表，归档挂在分病种服务记录上。\n- **异常与转诊独立于随访**：原随访完成或归档，不会关闭异常待办和转诊追踪。\n- **任务与异常/转诊的关系用 `cd_task.source_ref` 多态引用**，不在异常/转诊表里反向存任务 ID。\n",
             "## 2. 全量 ER（%d 张表 + sys_user，关键列）\n" % len(S.TABLES), "```mermaid\n" + mermaid() + "\n```\n", "## 3. 分域 ER\n"]
    for dk, dn in S.DOMAINS.items():
        parts += ["### %s %s\n" % (dk, dn), "```mermaid\n" + mermaid(dk) + "\n```\n"]
    parts.append("## 4. 关系清单\n\n见 [[完整表结构与关系#1. 关系总表（外键列 → 被引用表）]]。\n")
    (OUT / "ER图.md").write_text("\n".join(parts), encoding="utf-8")

def write_struct_md():
    imgs = [("A 居民与合规", "表结构-A-居民与合规"), ("B 纳管与责任", "表结构-B-纳管与责任"), ("C 任务与规则", "表结构-C-任务与规则"),
            ("D1 服务记录", "表结构-D1-服务记录"), ("D2 归档与核对", "表结构-D2-归档与核对"), ("E 异常与转诊", "表结构-E-异常与转诊"),
            ("F 统计与审计", "表结构-F-统计与审计")]
    L = [fm("一期表结构图", "草案待评审", ["慢病项目", "数据库设计", "表结构图"]), "# 一期表结构图\n",
         "> [!tip] 图中只有关键列；**全部列、索引、关系与完整 DDL 见 [[完整表结构与关系]]**。\n",
         "> [!note] 说明\n> 物理表级视图：字段名、SQL 类型、PK/FK/UQ 标记、关键索引。`UQ*` 表示复合唯一键的成员，不是单列唯一；`N:0..1` 表示可空外键。每张图只展示一个子系统，其余列以 `+ N more columns` 标出。`APPEND` 表示只追加（无 update/deleted）。所有表另含 `tenant_id`。\n"]
    for t, f in imgs:
        L += ["## %s\n" % t, "![[%s.png]]\n" % f, "SVG：[[%s.svg]]\n" % f]
    (OUT / "表结构图.md").write_text("\n".join(L), encoding="utf-8")

def write_ddl_md(body):
    L = [fm("一期 MySQL DDL 草案", "草案待评审", ["慢病项目", "数据库设计", "DDL"]), "# 一期 MySQL DDL 草案\n",
         "> [!warning] 草案，勿直接入库\n> 本文件由 `源/build.py` 生成（同目录 `源/ddl_mysql_draft.sql`）。尚未经评审，也**未在真实 MySQL 上执行**；仅用 sqlglot（mysql 方言）解析确认 CREATE TABLE 语法可解析。\n> 落地时按 [[新表落地清单]] 放入 Liquibase，并同步提供 PostgreSQL 版本。\n",
         "```sql\n" + body.strip() + "\n```\n"]
    (OUT / "DDL草案.md").write_text("\n".join(L), encoding="utf-8")


def main():
    fill_rel()
    if check():
        sys.exit(1)
    body = write_ddl()
    write_ddl_pg()
    write_dict()
    write_full()
    write_ddl_md(body)
    write_struct_md()
    made = []
    for key, title, layout, edges, cap in DIAGRAMS:
        p, w, h = schema_diagram(key, "一期表结构 · " + title, layout, edges, cap)
        to_png(p, w, h)
        made.append((key, w, h))
    p, w, h = er_overview()
    to_png(p, w, h)
    made.append(("ER-核心实体", w, h))
    (HERE / "mermaid_full.mmd").write_text(mermaid(), encoding="utf-8")
    for dk in S.DOMAINS:
        (HERE / ("mermaid_%s.mmd" % dk)).write_text(mermaid(dk), encoding="utf-8")
    write_er_md()
    print("tables", len(S.TABLES), "diagrams", made)

if __name__ == "__main__":
    main()
