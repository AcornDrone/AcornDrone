-- 읽기 전용 진단용 SQL. 실제 바인드 쿼리는 각 DAO에 있다.
SELECT table_name, column_name, data_type, nullable
FROM user_tab_cols WHERE table_name IN
('MEMBER','MEMBER_DRONE','BOARD','ATTACHMENT','DRONE','AREA','AREA_CODE','IMAGE','DETECTION')
AND user_generated='YES' ORDER BY table_name,internal_column_id;
SELECT constraint_name,search_condition_vc FROM user_constraints
 WHERE table_name='MEMBER' AND constraint_type='C';
SELECT board_type,del_yn,COUNT(*) AS cnt FROM board GROUP BY board_type,del_yn;
SELECT drone_id, COUNT(*) AS cnt FROM area WHERE del_yn='N' AND drone_id IS NOT NULL
 GROUP BY drone_id HAVING COUNT(*)>1;
SELECT sequence_name FROM user_sequences WHERE sequence_name = 'AREA_CODE_SEQ';

SELECT table_name, column_name, data_type, char_length
FROM user_tab_cols
WHERE (table_name IN ('DRONE','AREA','MEMBER_DRONE') AND column_name='DRONE_ID')
   OR (table_name IN ('IMAGE','DETECTION') AND column_name='CLEAN_PATH');

-- 선택 확장안 (아래는 실행되지 않는 검토용 주석)
-- -- API에 필요한 추가 필드. db/01_drone_db.sql로 생성한 개발 DB에서만 검토 후 1회 실행.
-- -- Oracle DDL은 자동 커밋된다. 기존 객체/컬럼 중복, 권한, 초기 데이터 확인 필수.
-- -- 기존 열 순서와 SELECT * 에 주는 영향을 줄이기 위해 신규 열은 INVISIBLE로 선언한다.
-- ALTER TABLE member ADD (
--   guide_seen CHAR(1) INVISIBLE DEFAULT 'N' NOT NULL CHECK(guide_seen IN ('Y','N')),
--   inactive_yn CHAR(1) INVISIBLE DEFAULT 'N' NOT NULL CHECK(inactive_yn IN ('Y','N')),
--   rejected_yn CHAR(1) INVISIBLE DEFAULT 'N' NOT NULL CHECK(rejected_yn IN ('Y','N')),
--   lock_reason NVARCHAR2(200) INVISIBLE
-- );
-- CREATE TABLE member_drone (
--   member_no VARCHAR2(11) REFERENCES member(member_no),
--   drone_id CHAR(16) REFERENCES drone(drone_id),
--   CONSTRAINT pk_member_drone PRIMARY KEY(member_no,drone_id)
-- );
-- ALTER TABLE drone ADD (
--   serial_no VARCHAR2(100) INVISIBLE UNIQUE,
--   specs NVARCHAR2(1000) INVISIBLE,
--   battery NUMBER(3) INVISIBLE CHECK(battery BETWEEN 0 AND 100),
--   altitude NUMBER(8) INVISIBLE
-- );
-- ALTER TABLE area ADD (media_id NUMBER(10) INVISIBLE);
-- -- 외부 미디어 식별자. 파일 ID와 경로 매칭은 파일 관리 서비스에서 담당한다.
-- DECLARE
--   next_area NUMBER;
-- BEGIN
--   SELECT NVL(MAX(area_id),0)+1 INTO next_area FROM area_code;
--   IF next_area>999 THEN
--     RAISE_APPLICATION_ERROR(-20001,'ID 범위를 먼저 검토하세요.');
--   END IF;
--   EXECUTE IMMEDIATE 'CREATE SEQUENCE area_code_seq START WITH '||next_area||' MAXVALUE 999 NOCYCLE NOCACHE';
-- END;
-- /
--
-- -- 일반 잠금 해제만으로 탈퇴/거절 계정이 복구되지 않도록 한다.
-- ALTER TABLE member ADD CONSTRAINT ck_dao_blocked
--   CHECK ((inactive_yn='N' AND rejected_yn='N') OR account_lock='Y');

-- API-10,11 대상 기체 저장용. DB 담당자 검토 전 실행 금지. 기존 보고서는 NULL 허용.
-- ALTER TABLE board ADD (drone_id CHAR(16) REFERENCES drone(drone_id));

-- API-07 CCTV 최대 4대
SELECT d.drone_id, d.drone_name, d.status, a.area_id, c.area_name

FROM drone d
LEFT JOIN (
    SELECT drone_id, MIN(area_id) AS area_id
    FROM area
    WHERE del_yn = 'N' AND drone_id IS NOT NULL
    GROUP BY drone_id
) a ON a.drone_id = d.drone_id
LEFT JOIN area_code c ON c.area_id = a.area_id
WHERE d.del_yn = 'N'
ORDER BY d.drone_name, d.drone_id FETCH FIRST 4 ROWS ONLY;

-- API-04 메인 기체
SELECT d.drone_id, d.drone_name, d.status, a.area_id, c.area_name

FROM drone d
LEFT JOIN (
    SELECT drone_id, MIN(area_id) AS area_id
    FROM area
    WHERE del_yn = 'N' AND drone_id IS NOT NULL
    GROUP BY drone_id
) a ON a.drone_id = d.drone_id
LEFT JOIN area_code c ON c.area_id = a.area_id
WHERE d.del_yn = 'N' AND d.drone_id = :drone_id;

-- API-04,07 이미지 페이지 (첫 페이지 after_seq=0, last_seq=2)
SELECT *
<<<<<<< HEAD
FROM (
    SELECT ROW_NUMBER() OVER (ORDER BY i.cap_dt DESC, i.orig_id DESC) AS seq,
           i.orig_id, i.orig_path AS original_url, i.clean_path AS restored_url,
           i.det_path AS detected_url, i.cap_dt, COUNT(*) OVER () AS img_count
    FROM image i
    JOIN area a ON i.area_id = a.area_id AND a.del_yn = 'N'
    WHERE i.area_id = :area_id
)
WHERE seq > :after_seq AND seq <= :last_seq
ORDER BY seq;

-- API-05 최근 이미지 10장
SELECT i.orig_id, i.cap_dt, t.obj_cls, COUNT(t.det_id) AS cnt
FROM (
    SELECT orig_id, cap_dt
    FROM image
    WHERE area_id = :area_id
    ORDER BY cap_dt DESC, orig_id DESC
    FETCH FIRST 10 ROWS ONLY
) i
LEFT JOIN detection t
ON t.orig_id = i.orig_id
GROUP BY i.orig_id, i.cap_dt, t.obj_cls
ORDER BY i.cap_dt, i.orig_id, t.obj_cls;

-- API-05 분류 목록
SELECT obj_cls, obj_name
FROM object_code
ORDER BY obj_cls;

-- API-06 전체 기체 사용 현황
SELECT COUNT(CASE WHEN status IN (1, 2) THEN 1 END) AS active,
       COUNT(CASE WHEN status = 0 THEN 1 END) AS idle,
       COUNT(*) AS total
FROM drone
WHERE del_yn = 'N';
=======
   FROM (
         SELECT ROW_NUMBER() OVER (
                     ORDER BY i.cap_dt DESC, i.orig_id DESC
               ) AS seq,
               i.orig_id,
               i.orig_path  AS original_url,
               i.clean_path AS restored_url,
               i.det_path   AS detected_url,
               COUNT(*) OVER () AS img_count
            FROM image i
         WHERE i.area_id = :area_id
         )
   WHERE seq <= 2
   ORDER BY seq;


SELECT * FROM area
>>>>>>> jihoon
