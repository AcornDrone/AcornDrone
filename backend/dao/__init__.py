"""AcornDrone DAO. 기본 호출은 dao.method(conn, ...). AuthDAO는 기존 인자 순서를 따른다.
트랜잭션과 인가, 토큰 폐기는 호출 서비스에서 담당한다.
"""

import oracledb


def set_rowfactory(cursor):
    keys = [col[0].lower() for col in cursor.description]

    def convert(*row):
        result = {}
        for k, v in zip(keys, row, strict=True):
            if isinstance(v, oracledb.LOB):
                v = v.read()
            elif isinstance(v, bytes):   # RAW → 32자 글자
                v = v.hex()
            result[k] = v
        return result

    cursor.rowfactory = convert


_RAW_PARAM_NAMES = frozenset({"did", "drone_id"})
_HEX_CHARS = frozenset("0123456789abcdefABCDEF")


def _normalize_params(conn, params):
    if not params or not isinstance(conn, oracledb.Connection):
        return params or {}
    normalized = {}
    for key, value in params.items():
        if (
            key in _RAW_PARAM_NAMES
            and isinstance(value, str)
            and len(value) == 32
            and all(ch in _HEX_CHARS for ch in value)
        ):
            normalized[key] = value.upper()
        else:
            normalized[key] = value
    return normalized


def query(conn, sql, params=None, *, single=False):
    with conn.cursor() as cur:
        cur.execute(sql, _normalize_params(conn, params))
        set_rowfactory(cur)
        return cur.fetchone() if single else cur.fetchall()


def one(conn, sql, **params):
    return query(conn, sql, params, single=True)


def execute(conn, sql, **params):
    with conn.cursor() as cur:
        cur.execute(sql, _normalize_params(conn, params))
        return cur.rowcount


def page_query(conn, sql, order, params, page, page_size):
    # sql, order는 DAO 내부에 고정된 SQL만 받는다.
    if type(page) is not int or type(page_size) is not int or min(page, page_size) < 1:
        raise ValueError("page와 page_size는 1 이상의 정수입니다.")
    total = one(conn, f"SELECT COUNT(*) AS cnt FROM ({sql})", **params)["cnt"]
    rows = query(
        conn,
        f"""{sql} ORDER BY {order}
        OFFSET :skip_rows ROWS FETCH NEXT :take_rows ROWS ONLY""",
        dict(params, skip_rows=(page - 1) * page_size, take_rows=page_size),
    )
    return {"items": rows, "total": total, "page": page, "page_size": page_size}


def has_column(conn, table, column):
    return (
        one(
            conn,
            """SELECT 1 AS ok FROM user_tab_cols
        WHERE table_name=:tbl AND column_name=:col""",
            tbl=table.upper(),
            col=column.upper(),
        )
        is not None
    )


def require(conn, table, column):
    if not has_column(conn, table, column):
        raise RuntimeError(
            f"{table}.{column} 누락. sql_list.sql의 해당 항목을 확인하세요."
        )
