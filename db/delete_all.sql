-- =====================================================================
-- 드론 프로젝트 테이블 전부 삭제  (데이터도 모두 영구 삭제됨, 되돌릴 수 없음)
-- 기존 테이블을 전부 지우고 01_drone_db.sql로 새로 만들 때만 사용
-- 실행 계정: detection
-- =====================================================================

-- 현재 테이블 12개 (자식 → 부모 순서)
DROP TABLE IF EXISTS log               CASCADE CONSTRAINTS PURGE;
DROP TABLE IF EXISTS detection         CASCADE CONSTRAINTS PURGE;
DROP TABLE IF EXISTS image             CASCADE CONSTRAINTS PURGE;
DROP TABLE IF EXISTS area              CASCADE CONSTRAINTS PURGE;
DROP TABLE IF EXISTS drone             CASCADE CONSTRAINTS PURGE;
DROP TABLE IF EXISTS attachment        CASCADE CONSTRAINTS PURGE;
DROP TABLE IF EXISTS board             CASCADE CONSTRAINTS PURGE;
DROP TABLE IF EXISTS member            CASCADE CONSTRAINTS PURGE;
DROP TABLE IF EXISTS object_code       CASCADE CONSTRAINTS PURGE;
DROP TABLE IF EXISTS weather_code      CASCADE CONSTRAINTS PURGE;
DROP TABLE IF EXISTS area_code         CASCADE CONSTRAINTS PURGE;
DROP TABLE IF EXISTS drone_status_code CASCADE CONSTRAINTS PURGE;
DROP TABLE IF EXISTS code              CASCADE CONSTRAINTS PURGE;
DROP SEQUENCE IF EXISTS area_sq;
DROP TABLE IF EXISTS login             CASCADE CONSTRAINTS PURGE;
DROP TABLE IF EXISTS unit              CASCADE CONSTRAINTS PURGE;
DROP TABLE IF EXISTS grade             CASCADE CONSTRAINTS PURGE;
DROP TABLE IF EXISTS class_code        CASCADE CONSTRAINTS PURGE;

-- 확인
SELECT table_name FROM user_tables ORDER BY table_name;
