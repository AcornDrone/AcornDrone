/* ============================================================
   AcornDrone Project
   Dashboard / CCTV
   Oracle Database 26ai
   ============================================================ */


/* ============================================================
   1. DRONE - 드론 정보
   ============================================================ */

CREATE TABLE drone (
    drone_id    NUMBER(10)      NOT NULL,
    drone_name  NVARCHAR2(50)   NOT NULL,
    status      NVARCHAR2(10)   NOT NULL,
    reg_dt      DATE            NOT NULL,
    del_yn      CHAR(1)         NOT NULL,

    CONSTRAINT pk_drone PRIMARY KEY (drone_id)
);

COMMENT ON TABLE drone IS '드론 정보';

COMMENT ON COLUMN drone.drone_id   IS '드론 번호';
COMMENT ON COLUMN drone.drone_name IS '드론명';
COMMENT ON COLUMN drone.status     IS '드론 상태';
COMMENT ON COLUMN drone.reg_dt     IS '등록일시';
COMMENT ON COLUMN drone.del_yn     IS '삭제 여부';


/* ============================================================
   2. AREA - 작전지 정보
   ============================================================ */

CREATE TABLE area (
    area_id     NUMBER(10)       NOT NULL,
    drone_id    NUMBER(10),
    area_name   NVARCHAR2(50)    NOT NULL,
    area_info   NVARCHAR2(200),
    reg_dt      DATE             NOT NULL,
    del_yn      CHAR(1)          NOT NULL,

    CONSTRAINT pk_area PRIMARY KEY (area_id),

    CONSTRAINT fk_area_drone
        FOREIGN KEY (drone_id)
        REFERENCES drone (drone_id)
);

COMMENT ON TABLE area IS '작전지 정보';

COMMENT ON COLUMN area.area_id   IS '작전지 번호';
COMMENT ON COLUMN area.drone_id  IS '드론 번호';
COMMENT ON COLUMN area.area_name IS '작전지명';
COMMENT ON COLUMN area.area_info IS '작전지 정보';
COMMENT ON COLUMN area.reg_dt    IS '등록일';
COMMENT ON COLUMN area.del_yn    IS '삭제 여부';


/* ============================================================
   3. OBJECT_CODE - 객체 탐지 분류
   ============================================================ */

CREATE TABLE object_code (
    obj_cls     NUMBER(2)       NOT NULL,
    obj_name    VARCHAR2(30)    NOT NULL,

    CONSTRAINT pk_object_code PRIMARY KEY (obj_cls)
);

COMMENT ON TABLE object_code IS '객체 탐지 분류';

COMMENT ON COLUMN object_code.obj_cls  IS '객체 분류 번호';
COMMENT ON COLUMN object_code.obj_name IS '객체 분류명';


/* ============================================================
   4. WEATHER_CODE - 악천후 환경 분류
   ============================================================ */

CREATE TABLE weather_code (
    wet_cls     NUMBER(2)       NOT NULL,
    wet_name    VARCHAR2(30)    NOT NULL,

    CONSTRAINT pk_weather_code PRIMARY KEY (wet_cls)
);

COMMENT ON TABLE weather_code IS '악천후 환경 분류';

COMMENT ON COLUMN weather_code.wet_cls  IS '환경 분류 번호';
COMMENT ON COLUMN weather_code.wet_name IS '환경 분류명';


/* ============================================================
   5. IMAGE - 드론 화면
   ============================================================ */

CREATE TABLE image (
    orig_id     NUMBER(10)      NOT NULL,
    area_id     NUMBER(10),
    orig_path   VARCHAR2(300)   NOT NULL,
    det_path    VARCHAR2(300)   NOT NULL,
    cap_dt      DATE            NOT NULL,

    CONSTRAINT pk_image PRIMARY KEY (orig_id),

    CONSTRAINT fk_image_area
        FOREIGN KEY (area_id)
        REFERENCES area (area_id)
);

COMMENT ON TABLE image IS '드론 화면';

COMMENT ON COLUMN image.orig_id   IS '원본 이미지 번호';
COMMENT ON COLUMN image.area_id   IS '작전지 번호';
COMMENT ON COLUMN image.orig_path IS '원본 화면 경로';
COMMENT ON COLUMN image.det_path  IS '객체 탐지 이후 경로';
COMMENT ON COLUMN image.cap_dt    IS '촬영일시';


/* ============================================================
   6. DETECTION - 탐지 결과
   ============================================================ */

CREATE TABLE detection (
    det_id      NUMBER(12)      NOT NULL,
    orig_id     NUMBER(10)      NOT NULL,
    obj_cls     NUMBER(2)       NOT NULL,
    wet_cls     NUMBER(2)       NOT NULL,
    clean_path  VARCHAR2(300)   NOT NULL,
    confidence  NUMBER(5,4)     NOT NULL,
    mAP         NUMBER(5,4)     NOT NULL,
    f1_score    NUMBER(5,4)     NOT NULL,
    x1          NUMBER(7,1)     NOT NULL,
    y1          NUMBER(7,1)     NOT NULL,
    x2          NUMBER(7,1)     NOT NULL,
    y2          NUMBER(7,1)     NOT NULL,
    det_dt      DATE            NOT NULL,

    CONSTRAINT pk_detection PRIMARY KEY (det_id),

    CONSTRAINT fk_detection_image
        FOREIGN KEY (orig_id)
        REFERENCES image (orig_id),

    CONSTRAINT fk_detection_object
        FOREIGN KEY (obj_cls)
        REFERENCES object_code (obj_cls),

    CONSTRAINT fk_detection_weather
        FOREIGN KEY (wet_cls)
        REFERENCES weather_code (wet_cls)
);

COMMENT ON TABLE detection IS '탐지 결과';

COMMENT ON COLUMN detection.det_id     IS '탐지 번호';
COMMENT ON COLUMN detection.orig_id    IS '원본 이미지 번호';
COMMENT ON COLUMN detection.obj_cls    IS '객체 분류 번호';
COMMENT ON COLUMN detection.wet_cls    IS '환경 분류 번호';
COMMENT ON COLUMN detection.clean_path IS '악천후 복원 화면 경로';
COMMENT ON COLUMN detection.confidence IS '신뢰도';
COMMENT ON COLUMN detection.mAP        IS '종합 지표';
COMMENT ON COLUMN detection.f1_score   IS '정밀도';
COMMENT ON COLUMN detection.x1         IS '좌상단 X';
COMMENT ON COLUMN detection.y1         IS '좌상단 Y';
COMMENT ON COLUMN detection.x2         IS '우하단 X';
COMMENT ON COLUMN detection.y2         IS '우하단 Y';
COMMENT ON COLUMN detection.det_dt     IS '탐지일시';