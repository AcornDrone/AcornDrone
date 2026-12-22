-- =====================================================================
-- 04. object_code (객체 탐지 분류)
-- 실행 계정: drone
-- 먼저 있어야 하는 부모 테이블: 없음
-- =====================================================================

CREATE TABLE object_code (
    obj_cls   NUMBER(1)     NOT NULL,
    obj_name  VARCHAR2(20)  NOT NULL,
    CONSTRAINT pk_object_code PRIMARY KEY (obj_cls)
);
COMMENT ON TABLE  object_code          IS '객체 탐지 분류';
COMMENT ON COLUMN object_code.obj_cls  IS '객체 분류 번호 0~6 (YOLO 클래스 번호)';
COMMENT ON COLUMN object_code.obj_name IS '객체 분류명';

-- 기본 데이터
-- 객체 분류  ※ 번호는 YOLO data.yaml 의 names 순서와 반드시 맞출 것
INSERT INTO object_code VALUES (0, 'Artillery');
INSERT INTO object_code VALUES (1, 'Missile');
INSERT INTO object_code VALUES (2, 'Radar');
INSERT INTO object_code VALUES (3, 'Rocket_Launcher');
INSERT INTO object_code VALUES (4, 'Soldier');
INSERT INTO object_code VALUES (5, 'Tank');
INSERT INTO object_code VALUES (6, 'Vehicle');

COMMIT;
