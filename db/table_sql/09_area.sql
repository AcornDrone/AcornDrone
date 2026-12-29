-- =====================================================================
-- 09. area (작전지)
-- 실행 계정: detection
-- 먼저 있어야 하는 부모 테이블: area_code, drone
-- =====================================================================

-- area_id는 area_code의 번호 그대로 사용, 식별관계
CREATE TABLE area (
    area_id    NUMBER(3)       NOT NULL,
    drone_id   RAW(16),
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
-- 작전지 운용 정보 27곳 (area_code 번호를 그대로 사용, 현재 배치 중인 드론만 연결)
INSERT INTO area (area_id, drone_id, area_info) VALUES (0, HEXTORAW('a99de3ca7cbd488aabcb3ed15ea07617'), NULL);  -- 포천 / 참매-03 배치 중
INSERT INTO area (area_id, drone_id, area_info) VALUES (1, NULL, NULL);  -- 인천
INSERT INTO area (area_id, drone_id, area_info) VALUES (2, NULL, NULL);  -- 화천
INSERT INTO area (area_id, drone_id, area_info) VALUES (3, NULL, NULL);  -- 아프가니스탄
INSERT INTO area (area_id, drone_id, area_info) VALUES (4, HEXTORAW('99d90bbdedb74db984d578ab97f9db65'), NULL);  -- 로드리게스 훈련장 / 독수리-03 배치 중
INSERT INTO area (area_id, drone_id, area_info) VALUES (5, HEXTORAW('24dfcd12d3184ee09c292e535691f1ed'), NULL);  -- 철원 / 독수리-01 배치 중
INSERT INTO area (area_id, drone_id, area_info) VALUES (6, NULL, NULL);  -- 영월
INSERT INTO area (area_id, drone_id, area_info) VALUES (7, NULL, NULL);  -- 원주
INSERT INTO area (area_id, drone_id, area_info) VALUES (8, NULL, NULL);  -- 평창
INSERT INTO area (area_id, drone_id, area_info) VALUES (9, NULL, NULL);  -- 홍천
INSERT INTO area (area_id, drone_id, area_info) VALUES (10, NULL, NULL);  -- 성남
INSERT INTO area (area_id, drone_id, area_info) VALUES (11, NULL, NULL);  -- 용인
INSERT INTO area (area_id, drone_id, area_info) VALUES (12, NULL, NULL);  -- 남양주
INSERT INTO area (area_id, drone_id, area_info) VALUES (13, NULL, NULL);  -- 파주
INSERT INTO area (area_id, drone_id, area_info) VALUES (14, NULL, NULL);  -- 고양
INSERT INTO area (area_id, drone_id, area_info) VALUES (15, NULL, NULL);  -- 의정부
INSERT INTO area (area_id, drone_id, area_info) VALUES (16, HEXTORAW('7cd5c1ad811143b4987d05fa5e656b1a'), NULL);  -- 연천 / 참매-01 배치 중
INSERT INTO area (area_id, drone_id, area_info) VALUES (17, HEXTORAW('3bff956e488b4cc498e9282b040c9d0d'), NULL);  -- 춘천 / 참매-02 배치 중
INSERT INTO area (area_id, drone_id, area_info) VALUES (18, HEXTORAW('e0520805b93145f08e882684d9542fe1'), NULL);  -- 양구 / 독수리-02 배치 중
INSERT INTO area (area_id, drone_id, area_info) VALUES (19, NULL, NULL);  -- 인제
INSERT INTO area (area_id, drone_id, area_info) VALUES (20, NULL, NULL);  -- 대전
INSERT INTO area (area_id, drone_id, area_info) VALUES (21, NULL, NULL);  -- 세종
INSERT INTO area (area_id, drone_id, area_info) VALUES (22, NULL, NULL);  -- 광주
INSERT INTO area (area_id, drone_id, area_info) VALUES (23, NULL, NULL);  -- 대구
INSERT INTO area (area_id, drone_id, area_info) VALUES (24, NULL, NULL);  -- 부산
INSERT INTO area (area_id, drone_id, area_info) VALUES (25, NULL, NULL);  -- 울산
INSERT INTO area (area_id, drone_id, area_info) VALUES (26, NULL, NULL);  -- 양산

COMMIT;
