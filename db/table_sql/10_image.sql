-- =====================================================================
-- 10. image (드론 화면)
-- 실행 계정: detection
-- 먼저 있어야 하는 부모 테이블: area
-- =====================================================================

CREATE TABLE image (
    orig_id     VARCHAR2(10)   NOT NULL,
    area_id     NUMBER(3),
    orig_path   VARCHAR2(300)  NOT NULL,
    clean_path  VARCHAR2(300)  NOT NULL,
    det_path    VARCHAR2(300)  NOT NULL,
    cap_dt      DATE           DEFAULT SYSDATE NOT NULL,
    CONSTRAINT pk_image PRIMARY KEY (orig_id),
    -- 작전지를 지우면 이미지는 남고 area_id만 비워짐
    CONSTRAINT fk_image_area FOREIGN KEY (area_id) REFERENCES area (area_id) ON DELETE SET NULL
);
COMMENT ON TABLE  image            IS '드론 화면';
COMMENT ON COLUMN image.orig_id    IS '원본 이미지 번호 (orig000001 ...)';
COMMENT ON COLUMN image.area_id    IS '작전지 번호 FK';
COMMENT ON COLUMN image.orig_path  IS '원본 화면 경로';
COMMENT ON COLUMN image.clean_path IS '악천후 복원 화면 경로';
COMMENT ON COLUMN image.det_path   IS '객체 탐지 이후 경로';
COMMENT ON COLUMN image.cap_dt     IS '촬영일시';
