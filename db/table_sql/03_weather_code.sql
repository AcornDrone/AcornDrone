-- =====================================================================
-- 03. weather_code (악천후 탐지 분류)
-- 실행 계정: drone
-- 먼저 있어야 하는 부모 테이블: 없음
-- =====================================================================

CREATE TABLE weather_code (
    wet_cls   NUMBER(1)     NOT NULL,
    wet_name  VARCHAR2(30)  NOT NULL,
    CONSTRAINT pk_weather_code PRIMARY KEY (wet_cls)
);
COMMENT ON TABLE  weather_code          IS '악천후 탐지 분류';
COMMENT ON COLUMN weather_code.wet_cls  IS '환경 분류 번호 (0,1,2...)';
COMMENT ON COLUMN weather_code.wet_name IS '환경 분류명';

-- 기본 데이터
-- 환경 분류  ※ 번호와 이름은 환경 분류 모델의 출력 순서와 반드시 맞출 것
INSERT INTO weather_code VALUES (0, 'clean');
INSERT INTO weather_code VALUES (1, 'dark');
INSERT INTO weather_code VALUES (2, 'dust');
INSERT INTO weather_code VALUES (3, 'fog');
INSERT INTO weather_code VALUES (4, 'rain');

COMMIT;
