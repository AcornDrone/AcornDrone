-- =====================================================================
-- 09. area (작전지)
-- 실행 계정: drone
-- 먼저 있어야 하는 부모 테이블: area_code, drone
-- =====================================================================

-- area_id는 area_code의 번호를 그대로 쓰는 PK이자 FK (식별 관계)
CREATE TABLE area (
    area_id    NUMBER(3)       NOT NULL,
    drone_id   CHAR(16),
    area_info  NVARCHAR2(200),
    del_yn     CHAR(1)         DEFAULT 'N' NOT NULL,
    reg_dt     DATE            DEFAULT SYSDATE NOT NULL,
    CONSTRAINT pk_area PRIMARY KEY (area_id),
    CONSTRAINT fk_area_code  FOREIGN KEY (area_id)  REFERENCES area_code (area_id),
    -- 드론을 지우면 작전지는 남고 drone_id만 비워짐
    CONSTRAINT fk_area_drone FOREIGN KEY (drone_id) REFERENCES drone (drone_id) ON DELETE SET NULL,
    CONSTRAINT ck_area_del CHECK (del_yn IN ('Y', 'N'))
);
COMMENT ON TABLE  area           IS '작전지';
COMMENT ON COLUMN area.area_id   IS '작전지 번호 PK/FK (area_code)';
COMMENT ON COLUMN area.drone_id  IS '배치된 드론 번호 FK (없으면 NULL)';
COMMENT ON COLUMN area.area_info IS '작전지 정보';
COMMENT ON COLUMN area.del_yn    IS '삭제 여부 Y/N';
COMMENT ON COLUMN area.reg_dt    IS '등록일';

-- 기본 데이터
-- 작전지 운용 정보 (area_code 번호를 그대로 사용)
INSERT INTO area (area_id, drone_id, area_info) VALUES (1, 'f415752514d94552', NULL);
INSERT INTO area (area_id, drone_id, area_info) VALUES (2, 'cbbc4d3d664c4752', NULL);
INSERT INTO area (area_id, drone_id, area_info) VALUES (3, '73a9a17cf0644ccd', NULL);
INSERT INTO area (area_id, drone_id, area_info) VALUES (4, 'aa77208861424c72', NULL);
INSERT INTO area (area_id, drone_id, area_info) VALUES (5, NULL,      NULL);

COMMIT;
