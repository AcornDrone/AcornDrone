"""SQLite 대역으로 데이터 처리와 바인딩을 확인한다. Oracle 구문 검증은 별도다."""

import re
import sqlite3
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from dao.auth_dao import AuthDAO
from dao import faq_repository as faq, notice_repository as notice
from dao import report_repository as report, user_repository as users
from dao import drone_repository as drones, zone_repository as zones
from dao.dashboard_dao import DashboardDAO

SCHEMA = """
CREATE TABLE member(member_no TEXT PRIMARY KEY,password TEXT,name TEXT,gender TEXT,unit_name TEXT,
 rank TEXT,birth_dt TEXT,grade TEXT DEFAULT 'user',approve_account TEXT DEFAULT 'N',
 login_fail_cnt INTEGER DEFAULT 0,account_lock TEXT DEFAULT 'N',death_dt TEXT);
CREATE TABLE board(board_id INTEGER PRIMARY KEY,member_no TEXT,board_type TEXT,title TEXT,
 content TEXT,del_yn TEXT DEFAULT 'N',mod_dt TEXT);
CREATE TABLE attachment(file_id TEXT PRIMARY KEY,board_id INTEGER,file_path TEXT,file_type TEXT,reg_dt TEXT);
CREATE TABLE drone(drone_id CHAR(16) PRIMARY KEY CHECK(length(drone_id)=16),drone_name TEXT,status INT DEFAULT 0,del_yn TEXT DEFAULT 'N');
CREATE TABLE drone_status_code(status INT,status_name TEXT);
CREATE TABLE area_code(area_id INTEGER PRIMARY KEY,area_name TEXT);
CREATE TABLE area(area_id INTEGER PRIMARY KEY,drone_id CHAR(16),del_yn TEXT DEFAULT 'N');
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
        sql = sql.replace("TRUNC(i.cap_dt,'HH24')", "substr(i.cap_dt,1,13)||':00:00'")
        sql = re.sub(r"SELECT \w+\.NEXTVAL AS num FROM dual", "SELECT 3 AS num", sql)
        sql = sql.replace(" RETURNING board_id INTO :new_id", "")
        var = params.pop("new_id", None)
        sql = sql.replace("FETCH FIRST 1 ROW ONLY", "LIMIT 1")
        self.cur = self.db.execute(sql, params)
        if var is not None:
            var.getvalue.return_value = [self.cur.lastrowid]
        self.rowcount = self.cur.rowcount
        self.description = self.cur.description

    def fetchone(self):
        row = self.cur.fetchone()
        return self.rowfactory(*row) if row else None

    def fetchall(self):
        return [self.rowfactory(*r) for r in self.cur]


class Cases(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript(SCHEMA)
        self.conn = Mock()
        self.conn.cursor.side_effect = lambda: Cursor(self.db)
        self.auth = AuthDAO()
        self.d = DashboardDAO()
        self.c = self.conn
        self.auth.do_save(
            dict(
                member_no="a",
                password="hash",
                name="A",
                gender="M",
                unit_name="x",
                rank="y",
                birth_dt="2000-01-01",
                grade="super",
            ),
            self.c,
        )

    def test_auth(self):
        self.assertEqual(self.auth.do_select_one("a", self.c)["grade"], "user")
        self.auth.do_update("a", 5, "N", self.c)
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
        f = dict(file_id="file0001", file_path="a.jpg", file_type="image")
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
            self.d.get_graph(self.c, "f415752514d94552")["series"][0]["counts"], [1]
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


if __name__ == "__main__":
    unittest.main()
