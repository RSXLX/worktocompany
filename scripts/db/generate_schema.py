#!/usr/bin/env python3
"""从后端源码生成各业务模块的 MySQL 建表脚本。

上游开源仓库只附带 system_* / infra_* 的建表 SQL，业务模块（OA、HRM、PMS……）的表结构没有随仓库发布。
但每个模块的单元测试都带有 H2 建表语句，实体类（*DO.java）又带有完整的字段注释，两者合起来足以还原表结构：

  1. 以 src/test/resources/sql/create_tables.sql 的列、长度、默认值、索引为准；
  2. 用实体类补列注释 / 表注释，识别 JSON、列表等需要更长存储的字段；
  3. 单测里没有的表（例如统计表），直接由实体类推导；
  4. 逐表对照实体类字段与列，缺列时报错，避免运行时才出现 Unknown column。

用法：
  python3 scripts/db/generate_schema.py            # 写入 server/sql/mysql/modules/*.sql
  python3 scripts/db/generate_schema.py --check    # 只检查，不写文件
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SERVER = ROOT / "server"
OUT = SERVER / "sql" / "mysql" / "modules"

# system / infra 已由官方脚本 sql/mysql/ruoyi-vue-pro.sql 提供；AI 三选一，使用 springai
SKIP_MODULES = {
    "yudao-module-system",
    "yudao-module-infra",
    "yudao-module-ai-langchain4j",
    "yudao-module-ai-agentscope",
}

BASE_COLUMNS = ["creator", "create_time", "updater", "update_time", "deleted", "tenant_id"]
BASE_COMMENTS = {
    "creator": "创建者",
    "create_time": "创建时间",
    "updater": "更新者",
    "update_time": "更新时间",
    "deleted": "是否删除",
    "tenant_id": "租户编号",
}

# 名称像正文 / 配置 / 快照的 text 字段，64KB 可能不够
LONG_NAME = re.compile(r"(content|html|body|xml|json|config|snapshot|script|sql|result|response|request|sdp)")


# 单测里不带长度的 varchar，名称像下面这些的按长文本处理，其余按 255
LONG_BARE = re.compile(r"(content|html|body|xml|json|config|snapshot|script|sql|result|response|request|property|properties|query|data)$")

# 后端新建时不赋值、后面又直接读取的列：单测建表没有写默认值，这里补上
DEFAULTS = {
    "crm_customer": {"follow_up_status": "0", "lock_status": "0", "deal_status": "0"},
    "erp_purchase_order": {"in_count": "0", "return_count": "0"},
    "erp_purchase_order_items": {"in_count": "0", "return_count": "0"},
    "erp_sale_order": {"out_count": "0", "return_count": "0"},
    "erp_sale_order_items": {"out_count": "0", "return_count": "0"},
    "erp_purchase_in": {"payment_price": "0"},
    "erp_purchase_return": {"refund_price": "0"},
    "erp_sale_out": {"receipt_price": "0"},
    "erp_sale_return": {"refund_price": "0"},
    "trade_order": {"comment_status": "0", "refund_point": "0"},
    "trade_order_item": {"comment_status": "0", "adjust_price": "0"},
    "trade_brokerage_withdraw": {"total_price": "0"},
    "product_comment": {"visible": "1", "reply_status": "0"},
    "wms_item_category": {"status": "0"},
}


def camel_to_snake(name: str) -> str:
    return re.sub(r"[A-Z]", lambda m: "_" + m.group(0).lower(), name).lstrip("_")


def sql_quote(text: str) -> str:
    return "'" + text.replace("\\", "\\\\").replace("'", "''") + "'"


# --------------------------------------------------------------------------- 实体类解析


class Field:
    def __init__(self, column, java_type, comment, handler, is_id, id_type):
        self.column = column
        self.java_type = java_type
        self.comment = comment
        self.handler = handler
        self.is_id = is_id
        self.id_type = id_type


class Entity:
    def __init__(self, table, comment, cls, parent, fields, path):
        self.table = table
        self.comment = comment
        self.cls = cls
        self.parent = parent
        self.fields = fields
        self.path = path


def first_line(javadoc: str) -> str:
    for raw in javadoc.split("\n"):
        line = raw.strip().lstrip("/").lstrip("*").strip().rstrip("*/").strip()
        if not line or line.startswith("@"):
            continue
        line = re.sub(r"\{@(?:link|code|linkplain)\s+([^}]*)\}", lambda m: m.group(1).split("#")[-1], line)
        line = re.sub(r"<[^>]+>", "", line)
        return line[:200]
    return ""


def class_fields(body: str):
    """只取类体第一层的字段，忽略内部类与方法。"""
    i, depth, stmt_start, n = 0, 0, 0, len(body)
    javadoc = ""
    out = []
    while i < n:
        two = body[i : i + 2]
        ch = body[i]
        if two == "/*":
            end = body.index("*/", i) + 2
            if depth == 0:
                if body.startswith("/**", i):
                    javadoc = body[i:end]
                if not body[stmt_start:i].strip():
                    stmt_start = end
            i = end
            continue
        if two == "//":
            end = body.find("\n", i)
            end = n if end < 0 else end
            if depth == 0:
                body = body[:i] + " " * (end - i) + body[end:]
            i = end
            continue
        if ch == '"':
            i += 1
            while body[i] != '"':
                i += 2 if body[i] == "\\" else 1
            i += 1
            continue
        if ch in "({[":
            depth += 1
        elif ch in ")}]":
            depth -= 1
            if ch == "}" and depth == 0:
                stmt_start = i + 1
                javadoc = ""
        elif ch == ";" and depth == 0:
            out.append((javadoc, body[stmt_start:i].strip()))
            stmt_start = i + 1
            javadoc = ""
        i += 1
    return out


def parse_entity(path: Path):
    src = path.read_text(encoding="utf-8")
    m = re.search(r"@TableName\(([^)]*)\)", src, re.S)
    if not m:
        return None
    name = re.search(r'value\s*=\s*"([^"]+)"', m.group(1)) or re.search(r'"([^"]+)"', m.group(1))
    if not name:
        return None
    decl = re.compile(
        r"public\s+(?:abstract\s+)?class\s+(\w+)(?:\s*<[^{>]*>)?(?:\s+extends\s+([\w.]+)(?:<[^{]*?>)?)?"
        r"(?:\s+implements\s+[^{]+)?\s*\{"
    ).search(src, m.end())
    if not decl:
        return None
    docs = list(re.finditer(r"/\*\*.*?\*/", src[: m.start()], re.S))
    comment = first_line(docs[-1].group(0)) if docs else ""
    comment = re.sub(r"\s*(DO|实体类?)$", "", comment).strip()

    # 每个文件只有一个顶层类；注释里可能有不成对的花括号，因此直接取到文件最后一个右花括号
    body = src[decl.end() : src.rindex("}")]

    fields = []
    for doc, stmt in class_fields(body):
        fm = re.search(r"private\s+(?!static)(?:final\s+)?([\w.<>,\s\[\]?]+?)\s+(\w+)\s*(?:=.*)?$", stmt, re.S)
        if not fm or re.search(r"\bstatic\b", stmt):
            continue
        ann = stmt[: fm.start()]
        tf = re.search(r"@TableField\((.*?)\)\s*(?=@|$)", ann.strip(), re.S)
        args = tf.group(1) if tf else ""
        if re.search(r"exist\s*=\s*false", args):
            continue
        col = re.search(r'value\s*=\s*"([^"]+)"', args) or re.match(r'\s*"([^"]+)"', args)
        handler = re.search(r"typeHandler\s*=\s*([\w.]+)\.class", args)
        tid = re.search(r"@TableId(?:\(([^)]*)\))?", ann)
        fields.append(
            Field(
                column=(col.group(1).strip("`") if col else camel_to_snake(fm.group(2))),
                java_type=re.sub(r"\s+", "", fm.group(1)),
                comment=first_line(doc),
                handler=(handler.group(1).split(".")[-1] if handler else None),
                is_id=bool(tid),
                id_type=(tid.group(1) if tid and tid.group(1) else ""),
            )
        )
    return Entity(name.group(1).strip("`"), comment, decl.group(1), decl.group(2) or "", fields, path)


# --------------------------------------------------------------------------- H2 DDL 解析


class Column:
    def __init__(self, name, type_, not_null, default, identity, generated=None):
        self.name = name
        self.type = type_
        self.not_null = not_null
        self.default = default
        self.identity = identity
        self.generated = generated  # 计算列表达式（MySQL 语法）


class Table:
    def __init__(self, name):
        self.name = name
        self.columns: "OrderedDict[str, Column]" = OrderedDict()
        self.primary = ["id"]
        self.keys: list[tuple[bool, str, list[str]]] = []


def split_top(text: str):
    parts, depth, cur, quote = [], 0, "", None
    for ch in text:
        if quote:
            cur += ch
            if ch == quote:
                quote = None
            continue
        if ch in "'\"`":
            quote = ch
            cur += ch
        elif ch == "(":
            depth += 1
            cur += ch
        elif ch == ")":
            depth -= 1
            cur += ch
        elif ch == "," and depth == 0:
            parts.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        parts.append(cur.strip())
    return parts


def names(text: str):
    return [re.sub(r"\(\d+\)|\s+(ASC|DESC)$", "", x.strip(), flags=re.I).strip('`" ') for x in split_top(text)]


def generated_expression(rest: str):
    """取出 GENERATED ALWAYS AS (…) 的表达式，并把 H2 写法换成 MySQL 写法。"""
    m = re.search(r"GENERATED\s+ALWAYS\s+AS\s*\(", rest, re.I)
    if not m:
        return None
    depth, i = 1, m.end()
    while depth:
        depth += {"(": 1, ")": -1}.get(rest[i], 0)
        i += 1
    expr = rest[m.end() : i - 1]
    expr = re.sub(r'"(\w+)"', r"`\1`", expr)
    return re.sub(r"=\s*FALSE", "= b'0'", re.sub(r"=\s*TRUE", "= b'1'", expr, flags=re.I), flags=re.I)


def parse_column(item: str, path: Path):
    cm = re.match(r'[`"]?(\w+)[`"]?\s+(\w+(?:\s+varying)?(?:\s*\([^)]*\))?)(.*)$', item, re.S | re.I)
    if not cm:
        raise SystemExit(f"{path}: 无法解析列定义: {item[:120]}")
    rest = cm.group(3)
    generated = generated_expression(rest)
    default = re.search(r"DEFAULT\s+('(?:[^']|\'\')*'|b'\d'|[\w.+-]+(?:\(\d*\))?)", rest, re.I)
    identity = bool(re.search(r"AS\s+IDENTITY|AUTO_INCREMENT", rest, re.I))
    inline_pk = bool(re.search(r"PRIMARY\s+KEY", rest, re.I))
    if default and default.group(1).upper() == "AS":  # GENERATED BY DEFAULT AS IDENTITY
        default = None
    col = Column(
        cm.group(1).lower(),
        re.sub(r"\s+", "", cm.group(2)).lower(),
        bool(re.search(r"NOT\s+NULL", rest, re.I)) or identity or inline_pk,
        default.group(1) if default and not generated else None,
        identity,
        generated,
    )
    return col, inline_pk


def parse_ddl(path: Path):
    sql = path.read_text(encoding="utf-8")
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    sql = re.sub(r"(?m)--[^\n]*$", "", sql)
    tables: "OrderedDict[str, Table]" = OrderedDict()
    for m in re.finditer(r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[`"]?(\w+)[`"]?\s*\(', sql, re.I):
        depth, i = 1, m.end()
        while depth:
            if sql[i] == "(":
                depth += 1
            elif sql[i] == ")":
                depth -= 1
            elif sql[i] == "'":
                i = sql.index("'", i + 1)
            i += 1
        table = Table(m.group(1).lower())
        for item in split_top(sql[m.end() : i - 1]):
            pk = re.match(r"(?:CONSTRAINT\s+\S+\s+)?PRIMARY\s+KEY\s*\((.*)\)", item, re.I | re.S)
            if pk:
                table.primary = names(pk.group(1))
                continue
            key = re.match(
                r"(?:CONSTRAINT\s+[`\"]?(\w+)[`\"]?\s+)?(UNIQUE\s+)?(?:KEY|INDEX)?\s*[`\"]?(\w+)?[`\"]?\s*\((.*)\)\s*$",
                item,
                re.I | re.S,
            )
            if key and re.match(r"(CONSTRAINT|UNIQUE|KEY|INDEX)\b", item, re.I):
                table.keys.append((bool(key.group(2)), key.group(3) or key.group(1) or "", names(key.group(4))))
                continue
            col, inline_pk = parse_column(item, path)
            if inline_pk:
                table.primary = [col.name]
            table.columns[col.name] = col
        tables[table.name] = table
    for m in re.finditer(r'ALTER\s+TABLE\s+[`"]?(\w+)[`"]?\s+ADD\s+(?:COLUMN\s+)?(?:IF\s+NOT\s+EXISTS\s+)?([^;]+);', sql, re.I):
        t = tables.get(m.group(1).lower())
        if t:
            col, _ = parse_column(m.group(2).strip(), path)
            t.columns[col.name] = col
    for m in re.finditer(
        r'CREATE\s+(UNIQUE\s+)?INDEX\s+(?:IF\s+NOT\s+EXISTS\s+)?[`"]?(\w+)[`"]?\s+ON\s+[`"]?(\w+)[`"]?\s*\(([^)]*)\)', sql, re.I
    ):
        t = tables.get(m.group(3).lower())
        if t:
            t.keys.append((bool(m.group(1)), m.group(2), names(m.group(4))))
    return tables


# --------------------------------------------------------------------------- 类型映射

JAVA_TYPES = {
    "Long": "bigint",
    "Integer": "int",
    "Short": "smallint",
    "Byte": "tinyint",
    "Boolean": "bit(1)",
    "String": "varchar(255)",
    "LocalDateTime": "datetime",
    "Date": "datetime",
    "LocalDate": "date",
    "LocalTime": "time",
    "YearMonth": "varchar(16)",
    "BigDecimal": "decimal(24,6)",
    "Double": "double",
    "Float": "float",
}


def mysql_type(col: Column, field: Field | None) -> str:
    raw = col.type
    base, args = re.match(r"([a-z]+)(?:\((.*)\))?", raw).groups()
    json_like = bool(field and field.handler and "Jackson" in field.handler) or bool(
        field and re.match(r"(Map|JSONObject|JsonNode|Object)\b", field.java_type)
    )
    if base == "number":  # H2 的 NUMBER 不带精度，按实体类字段类型还原
        return JAVA_TYPES.get(field.java_type, "decimal(24,6)") if field else "bigint"
    if base in ("bit", "boolean", "bool"):
        return "bit(1)"
    if base in ("timestamp", "datetime"):
        return "datetime" if not args or args == "0" else f"datetime({args})"
    if base in ("bigint", "long", "int", "integer", "tinyint", "smallint"):
        return {"integer": "int", "long": "bigint"}.get(base, base)
    if base in ("decimal", "numeric"):
        return f"decimal({args.replace(' ', '')})" if args else "decimal(24,6)"
    if base in ("double", "float", "real"):
        return "double"
    if base in ("date", "time", "json", "blob", "longblob", "varbinary", "binary"):
        return raw
    if base in ("clob", "longtext", "mediumtext", "charactervarying"):
        return "longtext"
    if base == "text":
        return "longtext" if LONG_NAME.search(col.name) or json_like else "text"
    if base in ("varchar", "char", "character"):
        if not args and LONG_BARE.search(col.name):
            return "longtext"
        length = int(args) if args else 255
        if length > 16000:
            return "longtext"
        if json_like:
            return "longtext" if length > 4096 or LONG_NAME.search(col.name) else "text"
        if length >= 2000:
            return "text"
        if field and field.handler and "ListTypeHandler" in field.handler:
            return f"varchar({max(length, 1024)})"
        return f"varchar({length})"
    raise SystemExit(f"未知列类型: {col.name} {raw}")


def mysql_default(col: Column, type_: str):
    if col.default is None or col.default.upper() == "NULL":
        return None
    d = col.default
    if type_ == "bit(1)":
        return "b'1'" if d.upper() in ("TRUE", "1", "B'1'", "'1'") else "b'0'"
    if type_.startswith("datetime"):
        return "CURRENT_TIMESTAMP" if "CURRENT_TIMESTAMP" in d.upper() or d.upper().startswith("NOW") else d
    if re.match(r"(text|longtext|json|.*blob)", type_):
        return None  # MySQL 不允许大字段带默认值
    if re.match(r"(varchar|char)", type_) and not d.startswith("'"):
        return sql_quote(d)
    if re.match(r"(bigint|int|tinyint|smallint|decimal|double)", type_):
        return d.strip("'") or None
    return d


# --------------------------------------------------------------------------- 生成


BASE_DEFINITIONS = [
    ("creator", "varchar(64)", "''"),
    ("create_time", "timestamp", "CURRENT_TIMESTAMP"),
    ("updater", "varchar(64)", "''"),
    ("update_time", "timestamp", "CURRENT_TIMESTAMP"),
    ("deleted", "bit", "FALSE"),
    ("tenant_id", "bigint", "0"),
]


def ensure_base_columns(table: Table, entity: Entity) -> None:
    """单测建表语句经常省略基础列；运行时 MyBatis 会自动填充它们，多租户插件也会拼接 tenant_id 条件。"""
    inherits_base = entity.parent in ("BaseDO", "TenantBaseDO")
    for name, type_, default in BASE_DEFINITIONS:
        if name in table.columns or (name != "tenant_id" and not inherits_base):
            continue
        table.columns[name] = Column(name, type_, name not in ("creator", "updater"), default, False)


def render(table: Table, entity: Entity | None, problems: list[str]) -> str:
    fields = {f.column: f for f in entity.fields} if entity else {}
    for name, value in DEFAULTS.get(table.name, {}).items():
        if name not in table.columns:
            problems.append(f"{table.name}.{name}: DEFAULTS 里的列不存在")
            continue
        table.columns[name].default = value
    if entity:
        ensure_base_columns(table, entity)
        for f in entity.fields:
            if f.column in table.columns:
                continue
            guess = JAVA_TYPES.get(f.java_type)
            if f.handler:
                guess = "varchar(1024)" if "ListTypeHandler" in f.handler else "text"
            if not guess:
                problems.append(f"{table.name}.{f.column}: 实体类有字段但无法推导类型（{f.java_type}）")
                continue
            table.columns[f.column] = Column(f.column, guess, f.is_id, None, False)
            table.columns.move_to_end(f.column)
            problems.append(f"{table.name}.{f.column}: 单测建表缺列，已按实体类补为 {guess}（提示）")
        # 基础列保持在最后
        for b in BASE_COLUMNS:
            if b in table.columns:
                table.columns.move_to_end(b)

    unique_cols = {c for u, _, cols in table.keys if u for c in cols}
    lines, row_chars = [], 0
    for col in table.columns.values():
        field = fields.get(col.name)
        type_ = mysql_type(col, field)
        default = mysql_default(col, type_)
        if default == "CURRENT_TIMESTAMP" and col.name not in ("create_time", "update_time"):
            default = None  # 支付时间、结束时间这类列，没有发生就应当是空
        is_pk = col.name in table.primary
        not_null = col.not_null
        if not_null and not is_pk and default is None and col.name not in unique_cols:
            # 单测的非空约束不完全可信：不少列后端并不总是赋值，插入时会报 doesn't have a default value。必填由接口校验
            not_null = False
        part = f"  `{col.name}` {type_}"
        if col.generated:
            lines.append(part + f" GENERATED ALWAYS AS ({col.generated}) VIRTUAL COMMENT '计算列，供查询与唯一索引使用'")
            continue
        if type_.startswith(("varchar", "char")):
            row_chars += int(re.search(r"\d+", type_).group(0))
        part += " NOT NULL" if not_null or is_pk else ""
        if col.identity or (is_pk and col.name == "id" and type_ == "bigint" and (not field or "INPUT" not in field.id_type)):
            part += " AUTO_INCREMENT"
        elif default is not None:
            part += f" DEFAULT {default}"
            if col.name == "update_time":
                part += " ON UPDATE CURRENT_TIMESTAMP"
        elif not (not_null or is_pk):
            part += " DEFAULT NULL" if not re.match(r"(text|longtext|json|.*blob)", type_) else " NULL"
        comment = (field.comment if field and field.comment else BASE_COMMENTS.get(col.name)) or ("编号" if col.name == "id" else "")
        if comment:
            part += f" COMMENT {sql_quote(comment)}"
        lines.append(part)
    if row_chars > 16000:
        problems.append(f"{table.name}: varchar 总长 {row_chars} 接近行大小上限，请改用 text")
    lines.append("  PRIMARY KEY (" + ", ".join(f"`{c}`" for c in table.primary) + ")")
    used = set()
    for idx, (unique, name, cols) in enumerate(table.keys):
        if any(c not in table.columns for c in cols):
            problems.append(f"{table.name}: 索引列不存在 {cols}")
            continue
        name = re.sub(rf"^{table.name}_", "", name) or f"{'uk' if unique else 'idx'}_{'_'.join(cols)}"[:60]
        while name in used:
            name += f"_{idx}"
        used.add(name)
        spec = []
        for c in cols:
            t = mysql_type(table.columns[c], fields.get(c))
            spec.append(f"`{c}`(191)" if t in ("text", "longtext") else f"`{c}`")
        lines.append(f"  {'UNIQUE ' if unique else ''}KEY `{name}` ({', '.join(spec)})")
    comment = entity.comment if entity and entity.comment else table.name
    return (
        f"DROP TABLE IF EXISTS `{table.name}`;\n"
        f"CREATE TABLE `{table.name}` (\n" + ",\n".join(lines) + "\n"
        f") ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = {sql_quote(comment)};\n"
    )


def table_from_entity(entity: Entity) -> Table:
    t = Table(entity.table)
    for f in entity.fields:
        if f.handler:
            guess = "varchar(1024)" if "ListTypeHandler" in f.handler else "text"
        else:
            guess = JAVA_TYPES.get(f.java_type, "varchar(255)")
        t.columns[f.column] = Column(f.column, guess, f.is_id, None, f.is_id and "INPUT" not in f.id_type)
        if f.is_id:
            t.primary = [f.column]
    return t


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="只检查，不写文件")
    args = parser.parse_args()

    problems: list[str] = []
    total = 0
    if not args.check:
        OUT.mkdir(parents=True, exist_ok=True)
    for module in sorted(p for p in SERVER.glob("yudao-module-*") if p.is_dir()):
        if module.name in SKIP_MODULES:
            continue
        entities: "OrderedDict[str, Entity]" = OrderedDict()
        for java in sorted(module.rglob("*.java")):
            if "/src/main/" in str(java) and "/dataobject/" in str(java):
                e = parse_entity(java)
                if e:
                    entities[e.table.lower()] = e
        tables: "OrderedDict[str, Table]" = OrderedDict()
        for ddl in sorted(module.rglob("create_tables.sql")):
            if "/src/test/" in str(ddl):
                tables.update(parse_ddl(ddl))
        chunks = []
        short = module.name.replace("yudao-module-", "").replace("ai-springai", "ai")
        for name, entity in entities.items():
            if re.match(r"(act_|flw_)", name):
                continue  # Flowable 自行建表
            if name not in tables:
                tables[name] = table_from_entity(entity)
                problems.append(f"{name}: 单测没有该表，已由实体类推导（提示）")
        for name, table in tables.items():
            if name not in entities:
                problems.append(f"{name}: 没有对应实体类，跳过（提示）")
                continue
            chunks.append(render(table, entities[name], problems))
        if not chunks:
            continue
        total += len(chunks)
        header = (
            f"-- {module.name}：{len(chunks)} 张表\n"
            f"-- 由 scripts/db/generate_schema.py 从实体类与单元测试建表语句生成，请勿手工修改\n\n"
            "SET NAMES utf8mb4;\nSET FOREIGN_KEY_CHECKS = 0;\n\n"
        )
        if not args.check:
            (OUT / f"{short}.sql").write_text(header + "\n".join(chunks) + "\nSET FOREIGN_KEY_CHECKS = 1;\n", encoding="utf-8")
        print(f"{module.name:<28} {len(chunks):>4} 张表")
    print(f"合计 {total} 张表")
    hard = [p for p in problems if "（提示）" not in p]
    for p in problems:
        print(("  - " if "（提示）" in p else "  ! ") + p)
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main())
