"""SQLite 대역으로 데이터 처리와 바인딩을 확인한다. Oracle 구문 검증은 별도다."""

import re
from contextlib import nullcontext
from types import SimpleNamespace
from fastapi import HTTPException
import sqlite3
import sys
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch

from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from schema import cctv_schemas

from schema.dashboard_schemas import DashboardResponse, GraphResponse, UsageResponse
from dao.cctv_dao import CCTVDAO
from dao.dashboard_dao import DashboardDAO
from dao import drone_dao, report_dao

# 실제 서비스 로직을 실행하되 .env 로딩과 Oracle 접속만 대체한다.
with patch.dict(sys.modules, {"core.database": SimpleNamespace(DBConnection=Mock())}):
    from service import cctv_service, dashboard_service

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
        sql = re.sub(r"FETCH FIRST (\d+) ROWS? ONLY", r"LIMIT \1", sql)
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
            if row.get("cap_dt"):
                row["cap_dt"] = datetime.fromisoformat(row["cap_dt"])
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
        for module in (cctv_service, dashboard_service):
            use_db = patch.object(module, "DBConnection")
            use_db.start().get_connection.side_effect = lambda: nullcontext(self.c)
            self.addCleanup(use_db.stop)
        self.did = "f415752514d94552"
        self.idle = "cbbc4d3d664c4752"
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
        self.assertEqual(self.d.get_active_count(self.c), {"active": 1, "idle": 1, "total": 2})
        self.assertIsNone(self.d.get_drone(self.c, "none"))
        self.assertEqual(self.d.get_drone_status(self.c, self.did)["status"], "복귀중")
        self.assertIsNone(self.d.get_drone_status(self.c, self.did)["battery"])

    def test_multiple_areas(self):
        self.db.execute("UPDATE area SET drone_id=?", (self.did,))
        rows = CCTVDAO.select_drones(self.c)
        self.assertEqual(len(rows), 2)
        self.assertEqual(len(self.d.get_all(self.c)), 2)
        for chosen in (1, 2):
            main = DashboardDAO.select_main_drone(self.c, self.did)
            rows = CCTVDAO.select_drones(self.c)
            self.assertEqual([r for r in rows if r["drone_id"] == self.did], [main])
            self.assertEqual(main["area_id"], chosen)
            self.db.execute("UPDATE area SET del_yn='Y' WHERE area_id=?", (chosen,))
        self.assertIsNone(self.d.get_drone(self.c, self.did)["area"])

    def test_image_without_detection(self):
        self.db.execute(
            "INSERT INTO image VALUES('i9',1,'raw','clean-only','result','2026-12-01 11:00')"
        )
        row = dashboard_service.get_dashboard(self.did)
        self.assertEqual(row.area.items[0].restored_url, "clean-only")
        self.assertEqual(row.status, 2)
        self.assertEqual(row.capture_time.isoformat(), "2026-12-01T11:00:00+09:00")

    def test_image_page(self):
        self.db.executescript("""
        INSERT INTO image VALUES('i1',1,'a','clean1','x','2026-12-01 10:00'),('i2',1,'b','clean2','y','2026-12-01 10:00');
        INSERT INTO detection VALUES('i1',1,'2026-12-01 10:01',0),('i1',2,'2026-12-01 10:02',1);
        """)
        self.assertEqual(CCTVDAO.select_images(self.c, 1)[0]["restored_url"], "clean2")
        page = CCTVDAO.select_images(self.c, 1, after=1, limit=1)
        self.assertEqual(page[0]["restored_url"], "clean1")
        self.assertEqual(CCTVDAO.select_images(self.c, 1, after=2), [])
        self.db.execute("UPDATE area SET del_yn='Y'")
        self.assertEqual(CCTVDAO.select_images(self.c, 1), [])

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
        item = dashboard_service.get_dashboard(self.did)
        self.assertIsNone(item.capture_time)
        self.assertEqual(item.area.img_count, 0)
        self.assertEqual(item.area.items, [])
        self.assertIsNone(dashboard_service.get_dashboard(self.idle).area)

    def test_service_cctvs(self):
        rows = cctv_service.get_cctvs().model_dump()["drones"]
        self.assertEqual(len(rows), 2)
        row = next(r for r in rows if r["drone_id"] == self.did)
        self.assertEqual(set(row), {"drone_id", "drone_name", "status", "area"})
        self.assertEqual(row["area"]["items"], [])
        self.db.execute("UPDATE drone SET del_yn='Y'")
        self.assertEqual(cctv_service.get_cctvs().drones, [])

    def test_cctv_nested_models(self):
        self.db.execute("INSERT INTO image VALUES('i1',1,'a','c','d','2026-12-01 03:00')")
        result = cctv_service.get_cctvs()
        self.assertIsInstance(result, cctv_schemas.CCTVResponse)
        drone = next(d for d in result.drones if d.drone_id == "f415752514d94552")
        self.assertIsInstance(drone, cctv_schemas.DroneSummary)
        self.assertIsInstance(drone.area, cctv_schemas.AreaSummary)
        self.assertIsInstance(drone.area.items[0], cctv_schemas.CCTVImage)
        self.assertEqual(drone.area.items[0].orig_id, "i1")

    def test_cctv_rejects_invalid_frame(self):
        self.db.execute("INSERT INTO image VALUES('123456789',1,'a','c','d','2026-12-01 03:00')")
        with self.assertRaises(ValidationError) as caught:
            cctv_service.get_cctvs()
        error = caught.exception.errors()[0]
        self.assertEqual(error["loc"][-1], "orig_id")
        self.assertEqual(error["type"], "string_too_long")

    def test_service_dashboard(self):
        result = dashboard_service.get_dashboard(self.did)
        self.assertIsInstance(result, DashboardResponse)
        self.assertEqual(result.area.area_name, "가")
        self.assertNotIn("areas", result.model_dump())
        self.db.execute("UPDATE drone SET del_yn='Y'")
        for fn in (dashboard_service.get_dashboard, dashboard_service.get_graph):
            for did in (self.did, "missing"):
                with self.assertRaises(HTTPException) as caught:
                    fn(did)
                self.assertEqual(caught.exception.status_code, 404)

    def seed_objects(self):
        self.db.executemany(
            "INSERT INTO object_code VALUES(?,?)", [(i, str(i)) for i in range(7)]
        )

    def test_service_graph(self):
        self.seed_objects()
        self.assertEqual(dashboard_service.get_graph(self.idle).times, [])
        self.db.executescript("""
        INSERT INTO image VALUES('i1',1,'a','c','d','2026-12-01 10:00:00'),
        ('i2',1,'a','c','d','2026-12-01 10:00:07');
        INSERT INTO detection VALUES('i1',1,'2026-12-01 10:01',0),
        ('i1',2,'2026-12-01 10:02',0), ('i1',3,'2026-12-01 10:03',1);
        """)
        graph = dashboard_service.get_graph(self.did)
        self.assertIsInstance(graph, GraphResponse)
        self.assertEqual(graph.times, [5, 12])
        self.assertEqual([s.counts for s in graph.series], [[2, 0], [1, 0]] + [[0, 0]] * 5)

    def test_window_bounds(self):
        self.seed_objects()
        self.db.executemany(
            "INSERT INTO image VALUES(?,1,'a','c','d',?)",
            [(f"i{i:02}", f"2026-12-01 10:00:{i:02}") for i in range(12)],
        )
        self.db.execute("INSERT INTO detection VALUES('i01',1,'2026-12-01 10:02',0)")
        rows = DashboardDAO.select_graph(self.c, 1)
        self.assertEqual([r["orig_id"] for r in rows], [f"i{i:02}" for i in range(2, 12)])
        graph = dashboard_service.get_graph(self.did)
        self.assertEqual(graph.times, list(range(5, 15)))
        self.assertTrue(all(s.counts == [0] * 10 for s in graph.series))

    def test_cctv_limit_and_pages(self):
        self.db.executescript("""
        INSERT INTO image VALUES('i1',1,'a','c','d','2026-12-01 03:00'),
        ('i2',1,'b','c','d','2026-12-01 04:00'),('i3',1,'c','c','d','2026-12-01 05:00');
        """)
        area = dashboard_service.get_dashboard(self.did).area
        drone = next(d for d in cctv_service.get_cctvs().drones if d.drone_id == self.did)
        self.assertEqual(area, drone.area)
        self.assertEqual([i.orig_id for i in area.items], ["i3", "i2"])
        self.assertEqual((area.img_count, area.next_after), (3, 2))
        page = CCTVDAO.select_images(self.c, 1, after=area.next_after)
        self.assertEqual([r["orig_id"] for r in page], ["i1"])
        self.db.executemany(
            "INSERT INTO drone(drone_id,drone_name) VALUES(?,?)",
            [(str(i).zfill(16), "A") for i in range(5)],
        )
        self.assertEqual([d.drone_id for d in cctv_service.get_cctvs().drones],
                         [str(i).zfill(16) for i in range(4)])
        self.assertEqual(len(self.d.get_all(self.c)), 7)
        self.assertEqual(dashboard_service.get_dashboard(self.did).area, area)

    def test_change_area_model(self):
        with self.assertRaises(ValidationError):
            drone_dao.change_areas_model(self.c, self.did, {"area_id": 0})
        model = drone_dao.change_areas_model(self.c, self.did, {"area_id": 2})
        self.assertEqual(model.area.area_id, 2)
        self.assertEqual(model.area.items, [])
        self.c.commit.assert_not_called()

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
        usage = UsageResponse.model_validate(dashboard_service.get_active_count())
        self.assertEqual((usage.active, usage.idle, usage.total), (1, 1, 2))
        self.db.execute("UPDATE drone SET del_yn='Y'")
        self.assertEqual(dashboard_service.get_active_count(), {"active": 0, "idle": 0, "total": 0})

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
