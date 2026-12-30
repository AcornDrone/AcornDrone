-- =====================================================================
-- 13. board 기본 데이터 (작전 상황 보고 2 / 공지 2 / FAQ 2)
-- 실행 계정: detection
-- 먼저 실행할 파일: 05_member, 06_board, 08_drone (01~12 모두 실행한 뒤 마지막에)
-- =====================================================================

-- 작전 상황 보고 2건
INSERT INTO board (member_no, drone_id, board_type, title, content, reg_dt)
VALUES ('17-70341298',
        (SELECT drone_id FROM drone WHERE drone_name = N'독수리-01'),
        'report',
        N'철원 지역 오전 정찰 결과 보고',
N'독수리-01 철원 작전지 정찰 결과 보고드립니다.
- 정찰 시간: 08:00 ~ 10:30
- 기상: 안개 (복원 화면으로 확인)
- 탐지: 차량 2대, 인원 4명 식별
- 특이사항: 없음, 지속 감시 예정',
        TO_DATE('2026-12-27 10:40', 'YYYY-MM-DD HH24:MI'));

INSERT INTO board (member_no, drone_id, board_type, title, content, reg_dt)
VALUES ('25-71000001',
        (SELECT drone_id FROM drone WHERE drone_name = N'참매-01'),
        'report',
        N'연천 작전지 야간 감시 이상 징후 보고',
N'참매-01 연천 작전지 야간 감시 중 이상 징후 보고드립니다.
- 감시 시간: 22:00 ~ 02:00
- 기상: 야간 저조도 (dark)
- 탐지: 미확인 차량 1대 접근 후 이탈
- 조치: 영상 보관, 상급 부대 보고 완료',
        TO_DATE('2026-12-28 02:20', 'YYYY-MM-DD HH24:MI'));

-- 공지사항 2건
INSERT INTO board (member_no, board_type, title, content, reg_dt)
VALUES ('05-10001', 'notice',
        N'정기 시스템 점검 안내 (12/31)',
N'12월 31일 02:00 ~ 04:00 서버 정기 점검이 진행됩니다.
점검 시간 동안 CCTV 화면 및 보고 작성이 일시 중단됩니다.',
        TO_DATE('2026-12-26 09:00', 'YYYY-MM-DD HH24:MI'));

INSERT INTO board (member_no, board_type, title, content, reg_dt)
VALUES ('05-10001', 'notice',
        N'드론 작전지 배치 변경 안내',
N'12월 셋째 주부터 독수리-01은 철원, 참매-01은 연천 작전지에 배치되었습니다.
작전지 변경 내역은 작전지 위치 변경 메뉴에서 확인하세요.',
        TO_DATE('2026-12-27 14:00', 'YYYY-MM-DD HH24:MI'));

-- FAQ 2건
INSERT INTO board (member_no, board_type, title, content, reg_dt)
VALUES ('05-10001', 'faq',
        N'로그인 계정이 잠겼을 때는 어떻게 하나요?',
N'비밀번호를 5회 연속 틀리면 계정이 잠깁니다.
소속 부대 관리자에게 잠금 해제를 요청하세요.',
        TO_DATE('2026-12-20 10:00', 'YYYY-MM-DD HH24:MI'));

INSERT INTO board (member_no, board_type, title, content, reg_dt)
VALUES ('05-10001', 'faq',
        N'원본 화면과 클린 화면은 무엇이 다른가요?',
N'원본 화면은 드론이 촬영한 그대로의 영상입니다.
클린 화면은 안개, 비, 먼지, 어두움 등 악천후를 AI로 제거해 선명하게 복원한 영상입니다.',
        TO_DATE('2026-12-21 10:00', 'YYYY-MM-DD HH24:MI'));

COMMIT;

-- 확인 (6행)
SELECT board_id, board_type, title, member_no, RAWTOHEX(drone_id) AS drone_id, reg_dt
FROM   board
ORDER  BY board_type, reg_dt;