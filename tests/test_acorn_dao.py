"""SQLite 대역으로 데이터 처리와 바인딩을 확인한다. Oracle 구문 검증은 별도다."""

import re
import sqlite3
import sys
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch

from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from schema import cctv_schemas

# 팀의 dashboard_schemas는 cctv_schemas를 최상위 모듈명으로 가져온다.
with patch.dict(sys.modules, {"cctv_schemas": cctv_schemas}):
    from schema.dashboard_schemas import DashboardResponse, GraphResponse

from dao import cctv_dao, drone_dao, report_dao
from dao.auth_dao import AuthDAO
from dao.drone_dao import AreaDAO, DroneDAO
from dao.member_dao import MemberDAO
from dao.report_dao import FaqDAO, NoticeDAO, ReportDAO

faq, notice, report = FaqDAO(), NoticeDAO(), ReportDAO()
users, drones, zones = MemberDAO(), DroneDAO(), AreaDAO()

SCHEMA = """
CREATE TABLE member(member_no TEXT PRIMARY KEY,password TEXT,name TEXT,gender TEXT,unit_name TEXT,
 rank TEXT,birth_dt TEXT,reg_dt TEXT DEFAULT CURRENT_TIMESTAMP,grade TEXT DEFAULT 'user',approve_account TEXT DEFAULT 'N',
 login_fail_cnt INTEGER DEFAULT 0,account_lock TEXT DEFAULT 'N',death_dt TEXT);
CREATE TABLE board(board_id INTEGER PRIMARY KEY,member_no TEXT,board_type TEXT,title TEXT,
 content TEXT,del_yn TEXT DEFAULT 'N',reg_dt TEXT DEFAULT CURRENT_TIMESTAMP,mod_dt TEXT);
CREATE TABLE attachment(file_id TEXT PRIMARY KEY,board_id INTEGER,file_path TEXT,file_type TEXT,reg_dt TEXT);
CREATE TABLE drone(drone_id CHAR(16) PRIMARY KEY CHECK(length(drone_id)=16),drone_name TEXT,status INT DEFAULT 0,del_yn TEXT DEFAULT 'N');
CREATE TABLE drone_status_code(status INT,status_name TEXT);
CREATE TABLE area_code(area_id INTEGER PRIMARY KEY,area_name TEXT);
CREATE TABLE area(area_id INTEGER PRIMARY KEY,area_info TEXT,drone_id CHAR(16),del_yn TEXT DEFAULT 'N');
CREATE TABLE image(orig_id TEXT,area_id INT,orig_path TEXT,clean_path TEXT NOT NULL,det_path TEXT,cap_dt TEXT);
CREATE TABLE detection(orig_id TEXT,det_id INT,det_dt TEXT,obj_cls INT);
CREATE TABLE object_code(obj_cls INT,obj_name TEXT);
INSERT INTO drone_status_code VALUES(0,'미사용'),(1,'사용중'),(2,'복귀중');
INSERT INTO drone(drone_id,drone_name,status) VALUES('f415752514d94552','가호',2),('cbbc4d3d664c4752','나호',0);
INSERT INTO area_code VALUES(1,'가'),(2,'나');
INSERT INTO area(area_id,drone_id) VALUES(1,'f415752514d94552'),(2,NULL);
CREATE TABLE user_tab_cols(table_name TEXT,column_name TEXT);
"""
EXTRA = """
ALTER TABLE member ADD guide_seen TEXT DEFAULT 'N';
ALTER TABLE member ADD inactive_yn TEXT DEFAULT 'N';
ALTER TABLE member ADD rejected_yn TEXT DEFAULT 'N';
ALTER TABLE member ADD lock_reason TEXT;
ALTER TABLE drone ADD serial_no TEXT;
CREATE UNIQUE INDEX uq_serial ON drone(serial_no);
ALTER TABLE drone ADD specs TEXT;
ALTER TABLE drone ADD battery INT;
ALTER TABLE drone ADD altitude INT;
ALTER TABLE area ADD media_id INT;
CREATE TABLE member_drone(member_no TEXT,drone_id CHAR(16));
INSERT INTO user_tab_cols SELECT UPPER(m.name),UPPER(p.name)
FROM sqlite_master m JOIN pragma_table_info(m.name) p WHERE m.type='table';
"""


class Cursor:
    def __init__(self, db):
        self.db = db

    def __enter__(self):
        return self

    def __exit__(self, *args):
        if hasattr(self, "cur"):
            self.cur.close()

    def var(self, _):
        return Mock()

    def setinputsizes(self, **types):
        pass

    def execute(self, sql, params):
        assert set(re.findall(r":(\w+)", sql)) == set(params), sql
        sql = sql.replace(" FOR UPDATE", "").replace("SYSDATE", "CURRENT_TIMESTAMP")
        sql = sql.replace(
            "OFFSET :skip_rows ROWS FETCH NEXT :take_rows ROWS ONLY",
            "LIMIT :take_rows OFFSET :skip_rows",
        )
        sql = re.sub(r" KEEP\s*\(DENSE_RANK LAST ORDER BY [^)]*\)", "", sql)
        sql = re.sub(r"TRUNC\(MONTHS_BETWEEN.*?/12\)", "42", sql)
        sql = sql.replace("TRUNC(t.det_dt,'HH24')", "substr(t.det_dt,1,13)||':00:00'")
        sql = re.sub(r"SELECT \w+\.NEXTVAL AS num FROM dual", "SELECT 3 AS num", sql)
        sql = sql.replace(" RETURNING board_id INTO :new_id", "")
        var = params.pop("new_id", None)
        sql = sql.replace("FETCH FIRST 1 ROW ONLY", "LIMIT 1")
        params = {
            k: v.isoformat(sep=" ") if isinstance(v, datetime) else v
            for k, v in params.items()
        }
        self.cur = self.db.execute(sql, params)
        if var is not None:
            var.getvalue.return_value = [self.cur.lastrowid]
        self.rowcount = self.cur.rowcount
        self.description = self.cur.description

    def fetchone(self):
        row = self.cur.fetchone()
        return self.rowfactory(*row) if row else None

    def fetchall(self):
        rows = [self.rowfactory(*r) for r in self.cur]
        for row in rows:
            if row.get("bucket"):
                row["bucket"] = datetime.fromisoformat(row["bucket"])
            if row.get("capture_time"):
                row["capture_time"] = datetime.fromisoformat(row["capture_time"])
        return rows


class Cases(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript(SCHEMA)
        self.conn = Mock()
        self.conn.cursor.side_effect = lambda: Cursor(self.db)
        self.auth = AuthDAO()
        self.d = DroneDAO()
        self.c = self.conn
        self.auth.do_save(
            {
                "member_no": "a",
                "password": "hash",
                "name": "A",
                "gender": "M",
                "unit_name": "x",
                "rank": "y",
                "birth_dt": "2000-01-01",
                "grade": "super",
            },
            self.c,
        )

    def test_auth(self):
        self.assertEqual(self.auth.do_select_one("a", self.c)["grade"], "user")
        self.auth.do_update("a", 5, "Y", self.c)
        self.assertEqual(self.auth.do_select_one("a", self.c)["account_lock"], "Y")
        self.assertEqual(self.auth.do_update("a", 0, "N", self.c), 0)
        self.assertEqual(users.unlock(self.c, "a"), 1)
        self.assertNotIn("password", users.find_detail(self.c, "a"))
        self.c.commit.assert_not_called()

    def test_users(self):
        self.db.executescript(EXTRA)
        users.save_guide(self.c, "a")
        self.assertTrue(users.get_guide(self.c, "a"))
        self.assertEqual(users.approve(self.c, "a"), 1)
        self.assertEqual(users.approve(self.c, "a"), 0)
        self.assertEqual(users.lock(self.c, "a", "reason"), 1)
        self.assertEqual(users.find_page(self.c, status="locked")["total"], 1)
        users.unlock(self.c, "a")
        users.deactivate(self.c, "a")
        self.assertEqual(users.unlock(self.c, "a"), 0)
        self.assertEqual(users.find_detail(self.c, "a")["status"], "inactive")

    def test_super(self):
        users.approve(self.c, "a")
        users.update_role(self.c, "a", "super")
        with self.assertRaises(ValueError):
            users.update_role(self.c, "a", "user")
        with self.assertRaises(ValueError):
            users.lock(self.c, "a")

    def test_rejected(self):
        self.db.executescript(EXTRA)
        users.approve(self.c, "a", False)
        self.assertEqual(users.find_detail(self.c, "a")["status"], "rejected")
        self.assertEqual(users.approve(self.c, "a"), 0)

    def test_post(self):
        f = {"file_id": "file0001", "file_path": "a.jpg", "file_type": "image"}
        n = report.insert(self.c, "a", "t", "c", f)["id"]
        self.assertIsNone(report.update(self.c, n, "b", title="bad"))
        self.assertEqual(report.delete_by_id(self.c, n, "b"), 0)
        self.assertEqual(
            report.update(self.c, n, "a", content="c2")["attachment"], "a.jpg"
        )
        self.assertIsNone(
            report.update(self.c, n, "a", remove_attachment=True)["attachment"]
        )
        self.assertEqual(report.delete_by_id(self.c, n, "a"), 1)
        self.assertEqual(report.find_page(self.c)["total"], 0)

    def test_board_types(self):
        n = notice.insert(self.c, "a", "안내", "본문")["id"]
        self.assertIsNone(faq.find_by_id(self.c, n))
        self.assertEqual(faq.delete_by_id(self.c, n), 0)
        self.assertEqual(notice.update(self.c, n, title="새 제목")["title"], "새 제목")
        q = faq.insert(self.c, "a", "질문", "답")["id"]
        self.assertEqual(faq.update(self.c, q, answer="답2")["answer"], "답2")
        self.assertEqual(faq.find_page(self.c, 2, 1)["items"], [])
        self.assertEqual(notice.delete_by_id(self.c, n), 1)
        self.assertEqual(faq.delete_by_id(self.c, q), 1)

    def test_zones(self):
        with self.assertRaises(ValueError):
            zones.delete_by_id(self.c, 1)
        with self.assertRaises(ValueError):
            drones.update_demo_zone(self.c, "cbbc4d3d664c4752", 1)
        self.assertEqual(
            drones.update_demo_zone(self.c, "f415752514d94552", 2)["sector"], "나"
        )
        self.assertEqual(zones.delete_by_id(self.c, 1), 1)
        self.assertEqual(len(zones.find_all(self.c)), 1)
        self.assertEqual(drones.delete_by_id(self.c, "cbbc4d3d664c4752"), 1)

    def test_extension(self):
        with self.assertRaises(RuntimeError):
            users.save_guide(self.c, "a")
        self.db.executescript(EXTRA)
        z = zones.insert(self.c, "새 구역", 10)["zone_id"]
        self.assertEqual(zones.update(self.c, z, media_id=11)["media_id"], 11)
        d = drones.insert(self.c, "SERIAL", z, "spec")
        self.assertEqual(d["sector"], "새 구역")
        self.assertRegex(d["drone_id"], r"^[0-9a-f]{16}$")
        with self.assertRaises(ValueError):
            drones.delete_by_id(self.c, d["drone_id"])

    def test_cctv(self):
        self.assertEqual(self.d.get_active_count(self.c), {"active": 1, "idle": 1})
        self.assertEqual(len(self.d.get_cctv_slots(self.c)["slots"]), 4)
        self.assertIsNone(self.d.get_drone(self.c, "none"))
        self.db.executescript("""
        INSERT INTO image VALUES('i1',1,'a','old','b','2026-12-01 10:00'),('i2',1,'c','clean','d','2026-12-01 11:00');
        INSERT INTO detection VALUES('i2',1,'2026-12-01 11:01',0);
        INSERT INTO object_code VALUES(0,'sample'),(1,'other');
        """)
        self.assertEqual(
            self.d.get_dashboard(self.c, "f415752514d94552")["restored_url"], "clean"
        )
        self.assertEqual(
            self.d.get_details(self.c, "f415752514d94552")["original_url"], "c"
        )
        self.assertEqual(
            self.d.get_graph(
                self.c, "f415752514d94552", now=datetime(2026, 12, 1, 11, 30)
            )["series"][0]["counts"],
            [0, 0, 0, 0, 0, 1],
        )

    def test_image_without_detection(self):
        self.db.execute(
            "INSERT INTO image VALUES('i9',1,'raw','clean-only','result','2026-12-01 11:00')"
        )
        row = self.d.get_dashboard(self.c, "f415752514d94552")
        self.assertEqual(row["restored_url"], "clean-only")
        self.assertEqual(row["area"]["items"][0]["restored_url"], "clean-only")
        self.assertEqual(row["status"], 2)
        self.assertEqual(row["drone"]["status"], "복귀중")

    def test_image_page(self):
        self.db.executescript("""
        INSERT INTO image VALUES('i1',1,'a','clean1','x','2026-12-01 10:00'),('i2',1,'b','clean2','y','2026-12-01 10:00');
        INSERT INTO detection VALUES('i1',1,'2026-12-01 10:01',0),('i1',2,'2026-12-01 10:02',1);
        """)
        self.assertEqual(
            self.d.get_details(self.c, "f415752514d94552")["restored_url"], "clean2"
        )
        self.assertEqual(
            self.d.get_images(self.c, 1, 1, 1)[0]["restored_url"], "clean1"
        )
        self.assertEqual(self.d.get_images(self.c, 1, 2, 1), [])

    def test_id_validation(self):
        self.db.executescript(EXTRA)
        for value in ("drone01", "Z" * 16, "a" * 17):
            with self.assertRaises(ValueError):
                drones.insert(self.c, "sn", 2, "spec", drone_id=value)
        self.assertEqual(
            drones.insert(self.c, "sn", 2, "spec", drone_id="abcdef1234567890")[
                "drone_id"
            ],
            "abcdef1234567890",
        )

    def test_no_frame(self):
        item = self.d.get_dashboard(self.c, "f415752514d94552")
        self.assertIsNone(item["restored_url"])
        self.assertEqual(item["area"]["img_count"], 0)
        self.assertIsNone(self.d.get_dashboard(self.c, "cbbc4d3d664c4752")["area"])

    def test_service_cctvs(self):
        rows = cctv_dao.get_cctvs(self.c, limit=4)["drones"]
        self.assertEqual(len(rows), 2)
        self.assertEqual(len(cctv_dao.get_cctvs(self.c, limit=1)["drones"]), 1)
        self.assertEqual(set(rows[1]), {"drone_id", "drone_name", "status", "area"})
        self.assertEqual(rows[1]["area"]["itmes"], [])
        self.assertEqual(rows[1]["drone_id"], "f415752514d94552")
        self.db.execute("UPDATE drone SET del_yn='Y'")
        self.assertEqual(cctv_dao.get_cctvs(self.c), {"drones": []})

    def test_cctv_nested_models(self):
        self.db.execute("INSERT INTO image VALUES('i1',1,'a','c','d','2026-12-01 03:00')")
        result = cctv_dao.get_cctv(self.c)
        self.assertIsInstance(result, cctv_schemas.CCTVResponse)
        self.assertEqual(result.model_dump(), cctv_dao.get_cctvs(self.c))
        drone = next(d for d in result.drones if d.drone_id == "f415752514d94552")
        self.assertIsInstance(drone, cctv_schemas.DroneSummary)
        self.assertIsInstance(drone.area, cctv_schemas.AreaSummary)
        self.assertIsInstance(drone.area.itmes[0], cctv_schemas.CCTVImage)
        self.assertEqual(drone.area.itmes[0].orig_id, "i1")

    def test_cctv_rejects_invalid_frame(self):
        self.db.execute("INSERT INTO image VALUES('123456789',1,'a','c','d','2026-12-01 03:00')")
        with self.assertRaises(ValidationError) as caught:
            cctv_dao.get_cctvs(self.c)
        error = caught.exception.errors()[0]
        self.assertEqual(error["loc"][-1], "orig_id")
        self.assertEqual(error["type"], "string_too_long")

    def test_service_dashboard(self):
        row = drone_dao.get_dashboard(self.c, "f415752514d94552")
        self.assertEqual(row["area"]["area_name"], "가")
        self.assertIsNone(row["capture_time"])
        self.assertIsNone(drone_dao.get_dashboard(self.c, "missing"))
        idle = drone_dao.get_dashboard(self.c, "cbbc4d3d664c4752")
        self.assertIsNone(idle["area"])
        self.assertIsNone(DashboardResponse.model_validate(idle).areas)

    def test_service_graph(self):
        did = "f415752514d94552"
        self.assertIsNone(drone_dao.get_graph(self.c, did))
        self.db.executemany(
            "INSERT INTO object_code VALUES(?,?)", [(i, str(i)) for i in range(7)]
        )
        self.db.executescript("""
        INSERT INTO image VALUES('i1',1,'a','clean','b','2026-12-01 10:00');
        INSERT INTO detection VALUES('i1',1,'2026-12-01 10:01',0);
        """)
        graph = drone_dao.get_graph(self.c, did, now=datetime(2026, 12, 1, 14, 15))
        self.assertEqual(GraphResponse.model_validate(graph).drone_id, did)
        self.assertEqual([t.hour for t in graph["times"]], list(range(9, 15)))
        self.assertEqual(graph["times"][0].isoformat(), "2026-12-01T09:00:00+09:00")
        self.assertEqual(
            [x["counts"] for x in graph["series"]], [[0, 1, 0, 0, 0, 0]] + [[0] * 6] * 6
        )

    def test_window_bounds(self):
        self.db.executescript("""
        INSERT INTO object_code VALUES(0,'A');
        INSERT INTO image VALUES('i1',1,'a','c','d','2026-12-01 03:00');
        INSERT INTO detection VALUES('i1',1,'2026-12-01 08:59:59',0),
        ('i1',2,'2026-12-01 09:00:00',0),('i1',3,'2026-12-01 14:05:01',0),
        ('i1',4,'2026-12-01 14:05:00',0);
        """)
        for day, counts in [(1, [1, 0, 0, 0, 0, 1]), (2, [0] * 6)]:
            g = drone_dao.get_graph(
                self.c, "f415752514d94552", now=datetime(2026, 12, day, 14, 5)
            )
            self.assertEqual(g["series"][0]["counts"], counts)

    def test_cctv_limit_and_pages(self):
        self.db.executescript("""
        INSERT INTO image VALUES('i1',1,'a','c','d','2026-12-01 03:00'),
        ('i2',1,'b','c','d','2026-12-01 04:00'),('i3',1,'c','c','d','2026-12-01 05:00');
        """)
        row = drone_dao.get_dashboard(self.c, "f415752514d94552")
        dashboard = DashboardResponse.model_validate(row)
        self.assertEqual(row["areas"], row["area"])
        self.assertEqual(dashboard.areas.model_dump(), row["area"])
        self.assertEqual(row["capture_time"].isoformat(), "2026-12-01T05:00:00+09:00")
        area = row["area"]
        self.assertEqual(area, cctv_dao.get_cctvs(self.c)["drones"][1]["area"])
        self.assertEqual([i["orig_id"] for i in area["itmes"]], ["i3", "i2"])
        self.assertEqual((area["img_count"], area["next_after"]), (3, 2))
        self.assertEqual(
            self.d.get_images(self.c, 1, area["next_after"])[0]["orig_id"], "i1"
        )
        self.db.executemany(
            "INSERT INTO drone(drone_id) VALUES(?)",
            [(str(i).zfill(16),) for i in range(5)],
        )
        self.assertEqual(len(cctv_dao.get_cctvs(self.c, limit=99)["drones"]), 4)

    def test_base_area(self):
        item = zones.insert(self.c, "신규", area_id=3, area_info="위치1")
        self.assertEqual(item["area_info"], "위치1")
        self.assertEqual(
            zones.update(self.c, 3, area_info="위치2")["area_info"], "위치2"
        )
        self.assertEqual(
            drone_dao.change_areas(self.c, "f415752514d94552", 3)["area"]["area_id"], 3
        )
        self.c.commit.assert_not_called()

    def test_serial_only(self):
        self.db.executescript(
            "ALTER TABLE drone ADD serial_no TEXT;"
            "INSERT INTO user_tab_cols VALUES('DRONE','SERIAL_NO');"
        )
        row = drones.insert(self.c, "S001")
        self.assertIsNone(row["sector"])
        self.assertEqual(drones.delete_by_id(self.c, row["drone_id"]), 1)

    def test_last_super_aliases(self):
        users.approve(self.c, "a")
        users.update_role(self.c, "a", "super")
        for method in (users.lock_account, users.do_delete):
            with self.assertRaises(ValueError):
                method(self.c, "a")
        with self.assertRaises(ValueError):
            users.update_death_dt(self.c, "a", datetime(2026, 12, 1))

    def test_serial_conflict(self):
        self.db.executescript(EXTRA)
        drones.insert(self.c, "same", 2, "x")
        with self.assertRaisesRegex(ValueError, "일련번호"):
            drones.insert(self.c, "same", 2, "x")

    def test_report_admin(self):
        bid = report.insert(self.c, "a", "t", "c")["id"]
        self.db.execute(
            "INSERT INTO member(member_no,grade,approve_account) VALUES('b','admin','Y')"
        )
        self.assertIsNone(report.update(self.c, bid, "b", title="bad"))
        users.lock(self.c, "b")
        self.assertEqual(report.delete_by_id(self.c, bid, "b"), 0)
        users.unlock(self.c, "b")
        self.assertEqual(report.delete_by_id(self.c, bid, "b"), 1)
        self.assertEqual(report_dao.get_reports(self.c), {"board": []})
        self.assertEqual(self.db.execute("SELECT del_yn FROM board").fetchone()[0], "Y")

    def test_report_drone(self):
        did = "f415752514d94552"
        with self.assertRaises(RuntimeError):
            report.insert(self.c, "a", "t", "c", drone_id=did)
        self.db.executescript(
            "ALTER TABLE board ADD drone_id CHAR(16); INSERT INTO user_tab_cols VALUES('BOARD','DRONE_ID');"
        )
        with self.assertRaises(LookupError):
            report.insert(self.c, "a", "t", "c", drone_id="invalid")
        bid = report.insert(self.c, "a", "t", "c", drone_id=did)["id"]
        report.update(self.c, bid, "a", drone_id="cbbc4d3d664c4752")
        self.assertEqual(
            self.db.execute("SELECT title,drone_id FROM board").fetchone(),
            ("t", "cbbc4d3d664c4752"),
        )

    def test_board_contract(self):
        for dao, listing, detail in [
            (notice, report_dao.get_notices, report_dao.get_notice),
            (faq, report_dao.get_faqs, report_dao.get_faq),
        ]:
            bid = dao.insert(self.c, "a", "t", "c")["id"]
            self.db.execute(
                "UPDATE board SET reg_dt='2030-01-01' WHERE board_id=?", (bid,)
            )
            dao.insert(self.c, "a", "next", "c")
            self.assertEqual(listing(self.c)["board"][0], detail(self.c, bid))
            dao.delete_by_id(self.c, bid)
            self.assertIsNone(detail(self.c, bid))

    def test_pending_lock(self):
        self.auth.do_update("a", 5, "Y", self.c)
        self.assertEqual(users.approve_account(self.c, "a"), 0)
        self.assertEqual(users.unlock_account(self.c, "a"), 1)
        row = self.auth.do_select_one("a", self.c)
        self.assertEqual((row["approve_account"], row["login_fail_cnt"]), ("N", 0))
        self.assertEqual(users.approve_account(self.c, "a"), 1)

    def test_service_usage(self):
        self.assertEqual(drone_dao.get_usage_counts(self.c), {"active": 1, "idle": 1})
        self.db.execute("UPDATE drone SET del_yn='Y'")
        self.assertEqual(drone_dao.get_usage_counts(self.c), {"active": 0, "idle": 0})

    def test_member_grade(self):
        users.do_save(
            self.c,
            {
                "member_no": "b",
                "password": "hash",
                "name": "B",
                "gender": "M",
                "unit_name": "x",
                "rank": "y",
                "birth_dt": "2000-01-01",
            },
        )
        self.assertEqual(self.auth.do_select_one("b", self.c)["grade"], "user")
        users.update_grade(self.c, "b", "ADMIN")
        self.assertEqual(self.auth.do_select_one("b", self.c)["grade"], "admin")

    def test_service_board_fields(self):
        for dao in (faq, notice, report):
            row = dao.insert(self.c, "a", "title", "body")
            self.assertEqual(row["board_id"], row["id"])
            self.assertEqual(row["member_no"], "a")
            self.assertEqual(row["board_type"], dao.kind)
            self.assertIsNotNone(row["reg_dt"])
            self.assertEqual(row["content"], "body")

    def test_service_lock_policy(self):
        self.auth.do_update("a", 5, "N", self.c)
        self.assertEqual(self.auth.do_select_one("a", self.c)["account_lock"], "N")
        self.auth.do_update("a", 6, "Y", self.c)
        self.assertEqual(self.auth.do_select_one("a", self.c)["account_lock"], "Y")


if __name__ == "__main__":
    unittest.main()
