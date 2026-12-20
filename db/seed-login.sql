-- =====================================================================
-- 로그인 테스트용 시드 데이터 (ERD: unit, member, login)
-- SQL Developer에서 실행. 2026-12-18
-- 테스트 계정 비밀번호는 전부 1234
-- =====================================================================

-- ---------------------------------------------------------------------
-- [0단계] 테이블이 있는지 먼저 확인
-- ---------------------------------------------------------------------
SELECT table_name FROM user_tables
 WHERE table_name IN ('UNIT', 'MEMBERS', 'LOGIN');
-- 3행이 나오면 1단계로 바로 이동
-- 0행이면 아래 [선택] DDL을 먼저 실행

-- ---------------------------------------------------------------------
-- [선택] 테이블이 없을 때만 실행: ERD 그대로 만든 DDL
-- ---------------------------------------------------------------------

-- CREATE TABLE unit (
--     unit_no    VARCHAR2(20)   NOT NULL,
--     unit_name  NVARCHAR2(50)  NOT NULL,
--     CONSTRAINT pk_unit PRIMARY KEY (unit_no)
-- );
-- drop table members;

-- CREATE TABLE members (
--     mil_no      VARCHAR2(11)   NOT NULL,
--     unit_no     VARCHAR2(20)   NOT NULL,
--     password    VARCHAR2(100)  NOT NULL,   -- 255 권장 (argon2 해시 97자)
--     name        VARCHAR2(50)   NOT NULL,
--     gender      CHAR(1)        NOT NULL,
--     rank        VARCHAR2(10)   NOT NULL,
--     birth_dt    DATE           NOT NULL,
--     grade_id    NUMBER(2)      NOT NULL,
--     grade_name  NVARCHAR2(20)  NOT NULL,
--     CONSTRAINT pk_members PRIMARY KEY (mil_no),
--     CONSTRAINT fk_members_unit FOREIGN KEY (unit_no) REFERENCES unit (unit_no)
-- );

-- CREATE TABLE login (
--     mil_no           VARCHAR2(11)  NOT NULL,
--     approve_account  CHAR(1)       NOT NULL,
--     login_fail_cnt   NUMBER(2)     NOT NULL,
--     account_lock     CHAR(1)       NOT NULL,
--     account_status   CHAR(1)       NOT NULL,
--     login_info       CHAR(1)       NOT NULL,
--     death            CHAR(1)       NOT NULL,
--     reg_dt           DATE          NOT NULL,
--     CONSTRAINT pk_login PRIMARY KEY (mil_no),
--     CONSTRAINT fk_login_members FOREIGN KEY (mil_no) REFERENCES members (mil_no)
-- );


-- ---------------------------------------------------------------------
-- [1단계] unit  (member가 unit_no FK를 참조하므로 제일 먼저)
-- ---------------------------------------------------------------------
INSERT INTO unit (unit_no, unit_name) VALUES ('U001', '제1드론대대');

-- ---------------------------------------------------------------------
-- [2단계] member  (password = '1234'의 argon2 해시. 3명 모두 같은 값을 써도 됨)
--   grade_id: 1 = 일반 사용자 (가정. 팀 코드값이 정해지면 그 값으로 변경)
--   gender  : 'M' / 'F'
-- ---------------------------------------------------------------------
INSERT INTO members (mil_no, unit_no, password, name, gender, rank, birth_dt, grade_id, grade_name)
VALUES ('24-00000001', 'U001',
        '$argon2id$v=19$m=65536,t=3,p=4$gw+DokuN1VA2m+YvmSRHKg$nvw3tHIB0SLzJy2ol3AeHvgizvGibIGmFpIreRIRIsQ',
        '김승인', 'M', '병장', DATE '2003-03-01', 1, '일반');

INSERT INTO members (mil_no, unit_no, password, name, gender, rank, birth_dt, grade_id, grade_name)
VALUES ('24-00000002', 'U001',
        '$argon2id$v=19$m=65536,t=3,p=4$gw+DokuN1VA2m+YvmSRHKg$nvw3tHIB0SLzJy2ol3AeHvgizvGibIGmFpIreRIRIsQ',
        '이대기', 'F', '상병', DATE '2004-05-10', 1, '일반');

INSERT INTO members (mil_no, unit_no, password, name, gender, rank, birth_dt, grade_id, grade_name)
VALUES ('24-00000003', 'U001',
        '$argon2id$v=19$m=65536,t=3,p=4$gw+DokuN1VA2m+YvmSRHKg$nvw3tHIB0SLzJy2ol3AeHvgizvGibIGmFpIreRIRIsQ',
        '박잠김', 'M', '일병', DATE '2005-07-20', 1, '일반');

-- ---------------------------------------------------------------------
-- [3단계] login  (member를 FK로 참조하므로 member 다음)
--   Y/N 의미 (가정):
--     approve_account  Y = 승인됨
--     account_lock     Y = 잠김
--     account_status   Y = 사용 중
--     login_info       Y = 첫 로그인 팝업 표시
--     death            Y = 사망판정 (데이터 잠금)
-- ---------------------------------------------------------------------
-- 승인된 정상 계정 → 로그인 성공(200)
INSERT INTO login (mil_no, approve_account, login_fail_cnt, account_lock, account_status, login_info, death, reg_dt)
       VALUES ('24-00000001', 'Y', 0, 'N', 'Y', 'Y', 'N', SYSDATE);
-- 미승인 계정 → 403
INSERT INTO login (mil_no, approve_account, login_fail_cnt, account_lock, account_status, login_info, death, reg_dt)
       VALUES ('24-00000002', 'N', 0, 'N', 'Y', 'Y', 'N', SYSDATE);
-- 잠긴 계정 → 423
INSERT INTO login (mil_no, approve_account, login_fail_cnt, account_lock, account_status, login_info, death, reg_dt)
       VALUES ('24-00000003', 'Y', 5, 'Y', 'Y', 'Y', 'N', SYSDATE);

COMMIT;   -- 빠뜨리면 파이썬(다른 세션)에서 데이터가 안 보임

-- ---------------------------------------------------------------------
-- [4단계] 확인
-- ---------------------------------------------------------------------
SELECT m.mil_no, m.name, l.approve_account, l.account_lock, l.login_fail_cnt
  FROM members m
  JOIN login l ON l.mil_no = m.mil_no
 ORDER BY m.mil_no;
ROLLBACK;
-- -- ---------------------------------------------------------------------
-- -- [초기화] 테스트를 다시 하고 싶을 때 (FK 역순으로 삭제)
-- -- ---------------------------------------------------------------------
-- DELETE FROM login  WHERE mil_no LIKE '24-0000000%';
-- DELETE FROM members WHERE mil_no LIKE '24-0000000%';
-- DELETE FROM unit   WHERE unit_no = 'U001';
-- COMMIT;
-- -- 잠금만 풀 때:
-- UPDATE login SET account_lock = 'N', login_fail_cnt = 0 WHERE mil_no = '24-00000001'; COMMIT;
