-- =====================================================================
-- 08. drone (드론)
-- 실행 계정: drone
-- 먼저 있어야 하는 부모 테이블: drone_status_code
-- =====================================================================

CREATE TABLE drone (
    drone_id    RAW(16)    NOT NULL,
    status      NUMBER(1)      DEFAULT 0 NOT NULL,
    drone_name  NVARCHAR2(50)  NOT NULL,
    del_yn      CHAR(1)        DEFAULT 'N' NOT NULL,
    reg_dt      DATE           DEFAULT SYSDATE NOT NULL,
    CONSTRAINT pk_drone PRIMARY KEY (drone_id),
    CONSTRAINT fk_drone_status FOREIGN KEY (status) REFERENCES drone_status_code (status),
    CONSTRAINT ck_drone_del CHECK (del_yn IN ('Y', 'N'))
);
COMMENT ON TABLE  drone            IS '드론';
COMMENT ON COLUMN drone.drone_id   IS '드론 번호 (UUID)';
COMMENT ON COLUMN drone.status     IS '드론 상태 FK 0(미사용), 1(사용중), 2(복귀중)';
COMMENT ON COLUMN drone.drone_name IS '드론명';
COMMENT ON COLUMN drone.del_yn     IS '삭제 여부 Y/N';
COMMENT ON COLUMN drone.reg_dt     IS '등록일시';

-- 기본 데이터
-- 드론
INSERT INTO drone (drone_id, status, drone_name) VALUES (HEXTORAW('f415752514d945529a1b8c3d4e5f6a7b'), 1, N'정찰 1호');
INSERT INTO drone (drone_id, status, drone_name) VALUES (HEXTORAW('cbbc4d3d664c47528b2c9d4e5f6a7b8c'), 1, N'정찰 2호');
INSERT INTO drone (drone_id, status, drone_name) VALUES (HEXTORAW('73a9a17cf0644ccda1c2d3e4f5a6b7c8'), 2, N'정찰 3호');
INSERT INTO drone (drone_id, status, drone_name) VALUES (HEXTORAW('aa77208861424c72b4d5e6f7a8b9c0d1'), 0, N'정찰 4호');

COMMIT;
