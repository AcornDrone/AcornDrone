-- =====================================================================
-- 08. drone (드론)
-- 실행 계정: detection
-- 먼저 있어야 하는 부모 테이블: drone_status_code,  board(FK 연결용)
-- =====================================================================

CREATE TABLE drone (
    drone_id    RAW(16)        NOT NULL,
    status      NUMBER(1)      DEFAULT 0 NOT NULL,
    drone_name  NVARCHAR2(50)  NOT NULL,
    del_yn      CHAR(1)        DEFAULT 'N' NOT NULL,
    reg_dt      DATE           DEFAULT SYSDATE NOT NULL,
    CONSTRAINT pk_drone PRIMARY KEY (drone_id),
    CONSTRAINT fk_drone_status FOREIGN KEY (status) REFERENCES drone_status_code (status),
    CONSTRAINT ck_drone_del CHECK (del_yn IN ('Y', 'N'))
);
COMMENT ON TABLE  drone            IS '드론';
COMMENT ON COLUMN drone.drone_id   IS '드론 번호 (UUID 16바이트)';
COMMENT ON COLUMN drone.status     IS '드론 상태 FK 0(미사용), 1(사용중), 2(복귀중)';
COMMENT ON COLUMN drone.drone_name IS '드론명';
COMMENT ON COLUMN drone.del_yn     IS '삭제 여부 Y/N';
COMMENT ON COLUMN drone.reg_dt     IS '등록일시';

-- board.drone_id FK (board가 drone보다 먼저 만들어져서 여기서 연결)
ALTER TABLE board ADD CONSTRAINT fk_board_drone
    FOREIGN KEY (drone_id) REFERENCES drone (drone_id) ON DELETE SET NULL;

-- 기본 데이터
-- 드론 10대 (drone_id는 고정 UUID)
INSERT INTO drone (drone_id, status, drone_name, reg_dt) VALUES (HEXTORAW('24dfcd12d3184ee09c292e535691f1ed'), 1, N'독수리-01', DATE '2026-12-08');
INSERT INTO drone (drone_id, status, drone_name, reg_dt) VALUES (HEXTORAW('e0520805b93145f08e882684d9542fe1'), 1, N'독수리-02', DATE '2026-12-08');
INSERT INTO drone (drone_id, status, drone_name, reg_dt) VALUES (HEXTORAW('99d90bbdedb74db984d578ab97f9db65'), 1, N'독수리-03', DATE '2026-12-08');
INSERT INTO drone (drone_id, status, drone_name, reg_dt) VALUES (HEXTORAW('9b7bdb29acdd40a3accb78ca244eb285'), 2, N'독수리-04', DATE '2026-12-08');
INSERT INTO drone (drone_id, status, drone_name, reg_dt) VALUES (HEXTORAW('e39b5c1b92374e839523eee656daa241'), 0, N'독수리-05', DATE '2026-12-08');
INSERT INTO drone (drone_id, status, drone_name, reg_dt) VALUES (HEXTORAW('7cd5c1ad811143b4987d05fa5e656b1a'), 1, N'참매-01', DATE '2026-12-08');
INSERT INTO drone (drone_id, status, drone_name, reg_dt) VALUES (HEXTORAW('3bff956e488b4cc498e9282b040c9d0d'), 1, N'참매-02', DATE '2026-12-08');
INSERT INTO drone (drone_id, status, drone_name, reg_dt) VALUES (HEXTORAW('a99de3ca7cbd488aabcb3ed15ea07617'), 1, N'참매-03', DATE '2026-12-08');
INSERT INTO drone (drone_id, status, drone_name, reg_dt) VALUES (HEXTORAW('8e0d535eef5c48a39cbb530f7efdf3b2'), 2, N'참매-04', DATE '2026-12-08');
INSERT INTO drone (drone_id, status, drone_name, reg_dt) VALUES (HEXTORAW('6a10f1886ce341b1961e489cd54e4ed1'), 0, N'참매-05', DATE '2026-12-08');

COMMIT;
