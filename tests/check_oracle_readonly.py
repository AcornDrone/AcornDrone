"""AcornDrone 최상위에서 python tests/check_oracle_readonly.py 실행. SELECT 전용."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from core.database import DBConnection
from dao import has_column, query
from dao.drone_dao import AreaDAO, DroneDAO
from dao.faq_dao import FAQDAO
from dao.member_dao import MemberDAO
from dao.notice_dao import NoticeDAO
from dao.report_dao import ReportDAO


def main():
    d = DroneDAO()
    with DBConnection.get_connection() as conn:
        columns = query(
            conn,
            """SELECT table_name, column_name, data_type, data_length
            FROM user_tab_cols WHERE (table_name IN ('DRONE','AREA','MEMBER_DRONE')
            AND column_name='DRONE_ID') OR (table_name IN ('IMAGE','DETECTION')
            AND column_name='CLEAN_PATH')""",
        )
        found = {
            (r["table_name"], r["column_name"]): (r["data_type"], r["data_length"])
            for r in columns
        }
        print("ERD 검사", found)
        for table in ("DRONE", "AREA", "MEMBER_DRONE"):
            key = (table, "DRONE_ID")
            if table == "MEMBER_DRONE" and key not in found:
                continue
            if found.get(key) != ("RAW", 16):
                raise SystemExit(
                    f"{table}.DRONE_ID가 RAW(16)이 아닙니다. DB 담당자에게 적용 상태를 확인하세요."
                )
        if ("IMAGE", "CLEAN_PATH") not in found:
            raise SystemExit(
                "IMAGE.CLEAN_PATH가 없습니다. 변경된 ERD 적용 여부를 확인하세요."
            )
        if ("DETECTION", "CLEAN_PATH") in found:
            print("주의: 기존 DETECTION.CLEAN_PATH도 남아 있습니다.")
        print("FAQ 수", FAQDAO.get_faqs(conn, 1, 1)["total"])
        print("Notice 수", NoticeDAO.get_notices(conn, 1, 1)["total"])
        print("Report 수", ReportDAO.get_reports(conn, 1, 1)["total"])
        print("Member 수", MemberDAO().find_page(conn, page_size=1)["total"])
        print("구역 수", len(AreaDAO().find_all(conn)))
        print("사용 현황", d.get_active_count(conn))
        rows = d.get_drones(conn)
        print("화면 수", len(rows))
        if rows:
            graph = d.get_graph(conn, rows[0]["drone"]["drone_id"])
            print("그래프 계열 수", len(graph["series"]))
        for table, field in [
            ("member", "guide_seen"),
            ("member_drone", "drone_id"),
            ("drone", "serial_no"),
            ("board", "drone_id"),
            ("area", "area_info"),
            ("area", "media_id"),
        ]:
            print(table, field, has_column(conn, table, field))


if __name__ == "__main__":
    main()
