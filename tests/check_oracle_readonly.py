"""AcornDrone 최상위에서 python tests/check_oracle_readonly.py 실행. SELECT 전용."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from core.database import DBConnection
from dao import (
    faq_repository,
    notice_repository,
    report_repository,
    user_repository,
    zone_repository,
)
from dao.dashboard_dao import DashboardDAO
from dao._db import has_column


def main():
    d = DashboardDAO()
    with DBConnection.get_connection() as conn:
        for module in (
            faq_repository,
            notice_repository,
            report_repository,
            user_repository,
        ):
            print(module.__name__, module.find_page(conn, page_size=1)["total"])
        print("구역 수", len(zone_repository.find_all(conn)))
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
            ("area", "media_id"),
        ]:
            print(table, field, has_column(conn, table, field))


if __name__ == "__main__":
    main()
