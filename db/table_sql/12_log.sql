-- =====================================================================
-- 12. log (드론 배치 로그)
-- 실행 계정: detection
-- 먼저 있어야 하는 부모 테이블: drone, area
-- =====================================================================

CREATE TABLE log (
    log_id    NUMBER(10)  GENERATED ALWAYS AS IDENTITY,
    drone_id  RAW(16)     NOT NULL,
    area_id   NUMBER(3)   NOT NULL,
    reg_dt    DATE        DEFAULT SYSDATE NOT NULL,
    CONSTRAINT pk_log PRIMARY KEY (log_id),
    CONSTRAINT fk_log_drone FOREIGN KEY (drone_id) REFERENCES drone (drone_id),
    -- 운용 중인 작전지(area)에만 배치 기록을 남김
    CONSTRAINT fk_log_area  FOREIGN KEY (area_id)  REFERENCES area (area_id)
);
COMMENT ON TABLE  log          IS '드론 배치 로그';
COMMENT ON COLUMN log.log_id   IS '로그 번호 (자동 1,2,3...)';
COMMENT ON COLUMN log.drone_id IS '드론 번호 FK (UUID)';
COMMENT ON COLUMN log.area_id  IS '작전지 번호 FK (area)';
COMMENT ON COLUMN log.reg_dt   IS '배치 일시';

CREATE INDEX ix_log_drone ON log (drone_id);
CREATE INDEX ix_log_area  ON log (area_id);

-- 기본 데이터
-- 드론 배치 기록 12건
INSERT INTO log (drone_id, area_id, reg_dt) VALUES (HEXTORAW('6a10f1886ce341b1961e489cd54e4ed1'), 14, TO_DATE('2026-12-09 09:00', 'YYYY-MM-DD HH24:MI'));  -- 고양 / 참매-05
INSERT INTO log (drone_id, area_id, reg_dt) VALUES (HEXTORAW('24dfcd12d3184ee09c292e535691f1ed'), 0, TO_DATE('2026-12-10 09:00', 'YYYY-MM-DD HH24:MI'));  -- 포천 / 독수리-01
INSERT INTO log (drone_id, area_id, reg_dt) VALUES (HEXTORAW('e0520805b93145f08e882684d9542fe1'), 2, TO_DATE('2026-12-11 09:00', 'YYYY-MM-DD HH24:MI'));  -- 화천 / 독수리-02
INSERT INTO log (drone_id, area_id, reg_dt) VALUES (HEXTORAW('7cd5c1ad811143b4987d05fa5e656b1a'), 13, TO_DATE('2026-12-12 09:00', 'YYYY-MM-DD HH24:MI'));  -- 파주 / 참매-01
INSERT INTO log (drone_id, area_id, reg_dt) VALUES (HEXTORAW('9b7bdb29acdd40a3accb78ca244eb285'), 1, TO_DATE('2026-12-14 09:00', 'YYYY-MM-DD HH24:MI'));  -- 인천 / 독수리-04
INSERT INTO log (drone_id, area_id, reg_dt) VALUES (HEXTORAW('24dfcd12d3184ee09c292e535691f1ed'), 5, TO_DATE('2026-12-15 14:00', 'YYYY-MM-DD HH24:MI'));  -- 철원 / 독수리-01
INSERT INTO log (drone_id, area_id, reg_dt) VALUES (HEXTORAW('7cd5c1ad811143b4987d05fa5e656b1a'), 16, TO_DATE('2026-12-17 13:00', 'YYYY-MM-DD HH24:MI'));  -- 연천 / 참매-01
INSERT INTO log (drone_id, area_id, reg_dt) VALUES (HEXTORAW('99d90bbdedb74db984d578ab97f9db65'), 4, TO_DATE('2026-12-18 08:00', 'YYYY-MM-DD HH24:MI'));  -- 로드리게스 훈련장 / 독수리-03
INSERT INTO log (drone_id, area_id, reg_dt) VALUES (HEXTORAW('e0520805b93145f08e882684d9542fe1'), 18, TO_DATE('2026-12-18 14:00', 'YYYY-MM-DD HH24:MI'));  -- 양구 / 독수리-02
INSERT INTO log (drone_id, area_id, reg_dt) VALUES (HEXTORAW('8e0d535eef5c48a39cbb530f7efdf3b2'), 19, TO_DATE('2026-12-19 09:00', 'YYYY-MM-DD HH24:MI'));  -- 인제 / 참매-04
INSERT INTO log (drone_id, area_id, reg_dt) VALUES (HEXTORAW('3bff956e488b4cc498e9282b040c9d0d'), 17, TO_DATE('2026-12-20 09:00', 'YYYY-MM-DD HH24:MI'));  -- 춘천 / 참매-02
INSERT INTO log (drone_id, area_id, reg_dt) VALUES (HEXTORAW('a99de3ca7cbd488aabcb3ed15ea07617'), 0, TO_DATE('2026-12-21 09:00', 'YYYY-MM-DD HH24:MI'));  -- 포천 / 참매-03

COMMIT;
