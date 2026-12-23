-- 읽기 전용 진단용 SQL. 실제 바인드 쿼리는 각 DAO에 있다.
SELECT table_name, column_name, data_type, nullable
FROM user_tab_cols WHERE table_name IN
('MEMBER','MEMBER_DRONE','BOARD','ATTACHMENT','DRONE','AREA','AREA_CODE','IMAGE','DETECTION')
AND user_generated='YES' ORDER BY table_name,internal_column_id;
SELECT constraint_name,search_condition_vc FROM user_constraints
 WHERE table_name='MEMBER' AND constraint_type='C';
SELECT board_type,del_yn,COUNT(*) AS cnt FROM board GROUP BY board_type,del_yn;
SELECT d.drone_id,c.area_name,s.status_name FROM drone d
 JOIN drone_status_code s ON d.status=s.status
 LEFT JOIN area a ON d.drone_id=a.drone_id AND a.del_yn='N'
 LEFT JOIN area_code c ON c.area_id=a.area_id WHERE d.del_yn='N';
SELECT drone_id, COUNT(*) AS cnt FROM area WHERE del_yn='N' AND drone_id IS NOT NULL
 GROUP BY drone_id HAVING COUNT(*)>1;
SELECT sequence_name FROM user_sequences WHERE sequence_name = 'AREA_CODE_SEQ';

SELECT table_name, column_name, data_type, char_length
FROM user_tab_cols
WHERE (table_name IN ('DRONE','AREA','MEMBER_DRONE') AND column_name='DRONE_ID')
   OR (table_name IN ('IMAGE','DETECTION') AND column_name='CLEAN_PATH');
