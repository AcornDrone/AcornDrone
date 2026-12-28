-- =====================================================================
-- 프로젝트 전용 계정 만들기  (각자 PC에서 딱 1번만)
-- 실행 계정: 관리자 계정 만든거 SYSTEM 계정으로 접속
-- =====================================================================
-- ※ "비밀번호를_여기에_입력" 부분을 각자 정한 비밀번호로 바꿔서 실행.
-- detection 계정 / FREEPDB1로 설정 저장
--   바꾼 비밀번호는 이 sql에 커밋하지 말고, 백엔드의 .env 에만 적으세요.

CREATE USER detection IDENTIFIED BY "pcwk";

GRANT CREATE SESSION, CREATE TABLE, CREATE SEQUENCE, CREATE VIEW TO detection;

ALTER USER detection QUOTA UNLIMITED ON USERS;

default tablespace DETECTION_TS

temporary tablespace temp;

grant dba to detection;