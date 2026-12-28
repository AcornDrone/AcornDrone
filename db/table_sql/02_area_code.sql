-- =====================================================================
-- 02. area_code (작전지 코드)
-- 실행 계정: detection
-- =====================================================================

CREATE TABLE area_code (
    area_id    NUMBER(3)      NOT NULL,
    area_name  NVARCHAR2(50)  NOT NULL,
    CONSTRAINT pk_area_code PRIMARY KEY (area_id)
);
COMMENT ON TABLE  area_code           IS '작전지 코드';
COMMENT ON COLUMN area_code.area_id   IS '작전지 번호 0,1,2...';
COMMENT ON COLUMN area_code.area_name IS '작전지명 (강남, 홍대 ...)';

-- 기본 데이터
-- 작전지 27곳
INSERT INTO area_code VALUES (0, N'포천');
INSERT INTO area_code VALUES (1, N'인천');
INSERT INTO area_code VALUES (2, N'화천');
INSERT INTO area_code VALUES (3, N'아프가니스탄');
INSERT INTO area_code VALUES (4, N'로드리게스 훈련장');
INSERT INTO area_code VALUES (5, N'철원');
INSERT INTO area_code VALUES (6, N'영월');
INSERT INTO area_code VALUES (7, N'원주');
INSERT INTO area_code VALUES (8, N'평창');
INSERT INTO area_code VALUES (9, N'홍천');
INSERT INTO area_code VALUES (10, N'성남');
INSERT INTO area_code VALUES (11, N'용인');
INSERT INTO area_code VALUES (12, N'남양주');
INSERT INTO area_code VALUES (13, N'파주');
INSERT INTO area_code VALUES (14, N'고양');
INSERT INTO area_code VALUES (15, N'의정부');
INSERT INTO area_code VALUES (16, N'연천');
INSERT INTO area_code VALUES (17, N'춘천');
INSERT INTO area_code VALUES (18, N'양구');
INSERT INTO area_code VALUES (19, N'인제');
INSERT INTO area_code VALUES (20, N'대전');
INSERT INTO area_code VALUES (21, N'세종');
INSERT INTO area_code VALUES (22, N'광주');
INSERT INTO area_code VALUES (23, N'대구');
INSERT INTO area_code VALUES (24, N'부산');
INSERT INTO area_code VALUES (25, N'울산');
INSERT INTO area_code VALUES (26, N'양산');

COMMIT;
