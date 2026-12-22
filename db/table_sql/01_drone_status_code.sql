-- =====================================================================
-- 01. drone_status_code (드론 상태)
-- 실행 계정: drone
-- 먼저 있어야 하는 부모 테이블: 없음
-- =====================================================================

CREATE TABLE drone_status_code (
    status       NUMBER(1)     NOT NULL,
    status_name  NVARCHAR2(3)  NOT NULL,
    CONSTRAINT pk_drone_status_code PRIMARY KEY (status)
);
COMMENT ON TABLE  drone_status_code             IS '드론 상태';
COMMENT ON COLUMN drone_status_code.status      IS '드론 상태 0(미사용), 1(사용중), 2(복귀중)';
COMMENT ON COLUMN drone_status_code.status_name IS '드론 상태 한글';

-- 기본 데이터
-- 드론 상태
INSERT INTO drone_status_code VALUES (0, N'미사용');
INSERT INTO drone_status_code VALUES (1, N'사용중');
INSERT INTO drone_status_code VALUES (2, N'복귀중');

COMMIT;
