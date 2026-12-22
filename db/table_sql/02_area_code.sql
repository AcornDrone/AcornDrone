-- =====================================================================
-- 02. area_code (작전지 코드)
-- 실행 계정: drone
-- 먼저 있어야 하는 부모 테이블: 없음
-- =====================================================================

CREATE TABLE area_code (
    area_id    NUMBER(3)      NOT NULL,
    area_name  NVARCHAR2(50)  NOT NULL,
    CONSTRAINT pk_area_code PRIMARY KEY (area_id)
);
COMMENT ON TABLE  area_code           IS '작전지 코드';
COMMENT ON COLUMN area_code.area_id   IS '작전지 번호 1,2,3...';
COMMENT ON COLUMN area_code.area_name IS '작전지명 (강남, 홍대 ...)';

-- 기본 데이터
-- 작전지
INSERT INTO area_code VALUES (1, N'포천');
INSERT INTO area_code VALUES (2, N'인천');
INSERT INTO area_code VALUES (3, N'화천');
INSERT INTO area_code VALUES (4, N'아프가니스탄');
INSERT INTO area_code VALUES (5, N'로드리게스 훈련장');

COMMIT;
