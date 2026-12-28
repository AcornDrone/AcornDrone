-- =====================================================================
-- 07. attachment (첨부파일)
-- 실행 계정: detection
-- 먼저 있어야 하는 부모 테이블: board
-- =====================================================================

CREATE TABLE attachment (
    file_id    VARCHAR2(10)   NOT NULL,
    board_id   NUMBER(10)     NOT NULL,
    file_path  VARCHAR2(300)  NOT NULL,
    file_type  VARCHAR2(10)   NOT NULL,
    reg_dt     DATE           DEFAULT SYSDATE NOT NULL,
    CONSTRAINT pk_attachment PRIMARY KEY (file_id),
    CONSTRAINT fk_attachment_board FOREIGN KEY (board_id) REFERENCES board (board_id) ON DELETE CASCADE,
    CONSTRAINT ck_attachment_type CHECK (file_type IN ('image', 'video'))
);
COMMENT ON TABLE  attachment           IS '첨부파일';
COMMENT ON COLUMN attachment.file_id   IS '파일 번호 (file000001, file000002 ...)';
COMMENT ON COLUMN attachment.board_id  IS '게시글 번호 FK';
COMMENT ON COLUMN attachment.file_path IS '파일 경로';
COMMENT ON COLUMN attachment.file_type IS '파일 구분 image/video';
COMMENT ON COLUMN attachment.reg_dt    IS '등록일시';
