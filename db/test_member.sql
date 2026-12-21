-- member 테이블 + 테스트 회원 6명
-- 실행 계정: drone
-- 파일 열고 drone 계정 접속 선택 (이미 되어있으면 pass) → F5
-- grade 코드: SUPER 최고관리자 / ADMIN 관리자 / USER 일반

SELECT USER FROM DUAL;

SELECT table_name
FROM user_tables
WHERE table_name = 'MEMBER';

CREATE TABLE member (
    member_no        VARCHAR2(11)    NOT NULL,
    password         VARCHAR2(100)   NOT NULL,
    name             NVARCHAR2(20)   NOT NULL,
    gender           CHAR(1)         NOT NULL,
    unit_name        NVARCHAR2(8)    NOT NULL,
    rank             NVARCHAR2(10)   NOT NULL,
    birth_dt         DATE            NOT NULL,
    grade            VARCHAR2(5)     DEFAULT 'USER' NOT NULL,
    reg_dt           DATE            DEFAULT SYSDATE NOT NULL,
    approve_account  CHAR(1)         DEFAULT 'N' NOT NULL,
    login_fail_cnt   NUMBER(2)       DEFAULT 0   NOT NULL,
    account_lock     CHAR(1)         DEFAULT 'N' NOT NULL,
    death_dt         DATE,
    CONSTRAINT pk_member PRIMARY KEY (member_no),
    CONSTRAINT ck_member_gender  CHECK (gender IN ('M', 'F')),
    CONSTRAINT ck_member_grade   CHECK (grade IN ('SUPER', 'ADMIN', 'USER')),
    CONSTRAINT ck_member_approve CHECK (approve_account IN ('Y', 'N')),
    CONSTRAINT ck_member_lock    CHECK (account_lock IN ('Y', 'N'))
);
COMMENT ON TABLE  member                 IS '회원';
COMMENT ON COLUMN member.member_no       IS '군번 (로그인 아이디)';
COMMENT ON COLUMN member.password        IS '비밀번호 (SHA-256 해시)';
COMMENT ON COLUMN member.name            IS '이름';
COMMENT ON COLUMN member.gender          IS '성별 M/F';
COMMENT ON COLUMN member.unit_name       IS '부대명';
COMMENT ON COLUMN member.rank            IS '계급';
COMMENT ON COLUMN member.birth_dt        IS '생년월일';
COMMENT ON COLUMN member.grade           IS '등급 SUPER/ADMIN/USER';
COMMENT ON COLUMN member.reg_dt          IS '가입일시';
COMMENT ON COLUMN member.approve_account IS '가입 승인 여부 Y/N';
COMMENT ON COLUMN member.login_fail_cnt  IS '로그인 실패 횟수 (5회 이상 잠금)';
COMMENT ON COLUMN member.account_lock    IS '계정 잠금 여부 Y/N';
COMMENT ON COLUMN member.death_dt        IS '사망일자 (기본 null처리, 입력되면 로그인 불가)';

-- ---------------------------------------------------------------------
-- 테스트 회원 6명 (비밀번호 암호화 -> SHA-256...?)
-- ---------------------------------------------------------------------
INSERT INTO member (member_no, password, name, gender, unit_name, rank, birth_dt, grade, reg_dt, approve_account, login_fail_cnt, account_lock)
VALUES ('05-10001', LOWER(RAWTOHEX(STANDARD_HASH('test01', 'SHA256'))), N'김중령', 'M', N'맹호대대', N'중령', DATE '1980-03-15', 'SUPER', SYSDATE - 30, 'Y', 0, 'N');
INSERT INTO member (member_no, password, name, gender, unit_name, rank, birth_dt, grade, reg_dt, approve_account, login_fail_cnt, account_lock)
VALUES ('12-10002', LOWER(RAWTOHEX(STANDARD_HASH('test02', 'SHA256'))), N'이인사', 'M', N'승리대대', N'대위', DATE '1990-07-02', 'ADMIN', SYSDATE - 20, 'Y', 0, 'N');
INSERT INTO member (member_no, password, name, gender, unit_name, rank, birth_dt, grade, reg_dt, approve_account, login_fail_cnt, account_lock)
VALUES ('20-10003', LOWER(RAWTOHEX(STANDARD_HASH('test03', 'SHA256'))), N'박정훈', 'F', N'백호대대', N'중위', DATE '1993-11-20', 'ADMIN', SYSDATE - 20, 'Y', 0, 'N');
-- 계정 잠금
INSERT INTO member (member_no, password, name, gender, unit_name, rank, birth_dt, grade, reg_dt, approve_account, login_fail_cnt, account_lock)
VALUES ('44-44444444', LOWER(RAWTOHEX(STANDARD_HASH('test04', 'SHA256'))), N'최병장', 'M', N'돌진대대', N'병장', DATE '2003-01-10', 'USER', SYSDATE - 10, 'Y', 5, 'Y');
-- 가입 승인 완료
INSERT INTO member (member_no, password, name, gender, unit_name, rank, birth_dt, grade, reg_dt, approve_account, login_fail_cnt, account_lock)
VALUES ('55-55555555', LOWER(RAWTOHEX(STANDARD_HASH('test05', 'SHA256'))), N'정상병', 'M', N'맹호대대', N'상병', DATE '2004-05-25', 'USER', SYSDATE - 5, 'Y', 0, 'N');
-- 가입 승인 대기
INSERT INTO member (member_no, password, name, gender, unit_name, rank, birth_dt, grade, reg_dt, approve_account, login_fail_cnt, account_lock)
VALUES ('17-73041298', LOWER(RAWTOHEX(STANDARD_HASH('test06', 'SHA256'))), N'김범수', 'M', N'영웅대대', N'병장', DATE '2026-12-18', 'USER', SYSDATE - 1, 'N', 0, 'N');

COMMIT;

-- 확인
SELECT member_no, name, rank, grade, approve_account, login_fail_cnt, account_lock, death_dt FROM member ORDER BY member_no;
