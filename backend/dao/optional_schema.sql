-- (가칭) API에 필요한 추가 필드. db/01_drone_db.sql로 생성한 개발 DB에서만 검토 후 1회 실행.
-- Oracle DDL은 자동 커밋된다. 기존 객체/컬럼 중복, 권한, 초기 데이터 확인 필수.
-- 기존 열 순서와 SELECT * 에 주는 영향을 줄이기 위해 신규 열은 INVISIBLE로 선언한다.
ALTER TABLE member ADD (
  guide_seen CHAR(1) INVISIBLE DEFAULT 'N' NOT NULL CHECK(guide_seen IN ('Y','N')),
  inactive_yn CHAR(1) INVISIBLE DEFAULT 'N' NOT NULL CHECK(inactive_yn IN ('Y','N')),
  rejected_yn CHAR(1) INVISIBLE DEFAULT 'N' NOT NULL CHECK(rejected_yn IN ('Y','N')),
  lock_reason NVARCHAR2(200) INVISIBLE
);
CREATE TABLE member_drone (
  member_no VARCHAR2(11) REFERENCES member(member_no),
  drone_id VARCHAR2(7) REFERENCES drone(drone_id),
  CONSTRAINT pk_member_drone PRIMARY KEY(member_no,drone_id)
);
ALTER TABLE drone ADD (
  serial_no VARCHAR2(100) INVISIBLE UNIQUE,
  specs NVARCHAR2(1000) INVISIBLE,
  battery NUMBER(3) INVISIBLE CHECK(battery BETWEEN 0 AND 100),
  altitude NUMBER(8) INVISIBLE
);
ALTER TABLE area ADD (media_id NUMBER(10) INVISIBLE);
-- 외부 미디어 식별자. 파일 ID와 경로 매칭은 파일 관리 서비스에서 담당한다.
DECLARE
  next_area NUMBER;
  next_drone NUMBER;
BEGIN
  SELECT NVL(MAX(area_id),0)+1 INTO next_area FROM area_code;
  SELECT NVL(MAX(TO_NUMBER(SUBSTR(drone_id,2))),0)+1 INTO next_drone
    FROM drone WHERE REGEXP_LIKE(drone_id,'^D[0-9]{6}$');
  IF next_area>999 OR next_drone>999999 THEN
    RAISE_APPLICATION_ERROR(-20001,'ID 범위를 먼저 검토하세요.');
  END IF;
  EXECUTE IMMEDIATE 'CREATE SEQUENCE area_code_seq START WITH '||next_area||' MAXVALUE 999 NOCYCLE NOCACHE';
  EXECUTE IMMEDIATE 'CREATE SEQUENCE dao_drone_seq START WITH '||next_drone||' MAXVALUE 999999 NOCYCLE NOCACHE';
END;
/

-- 일반 잠금 해제만으로 탈퇴/거절 계정이 복구되지 않도록 한다.
ALTER TABLE member ADD CONSTRAINT ck_dao_blocked
  CHECK ((inactive_yn='N' AND rejected_yn='N') OR account_lock='Y');
