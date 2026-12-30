# <<공통>> 00_create_user.sql을 읽고 실행시켜 계정을 생성하고
# 이후 방식1과 방식2 중 하나로 테이블을 생성하면 됩니다.

# <<방식1>> 01_drone_db.sql로 모든 테이블을 한 번에 생성할 수 있습니다.


# <<방식2>> table_sql 폴더의 각 sql은 테이블을 하나씩 생성하는 sql입니다.

`../01_drone_db.sql` 을 테이블마다 나눈 파일입니다.
각 파일 = CREATE TABLE + COMMENT + INSERT(테스트용 데이터) + COMMIT

※ `01_drone_db.sql` 로 한 번에 테이블을 생성하거나 본 폴더 안의 sql을 순차적으로 실행시켜 테이블을 생성하시면 됩니다.

FK 때문에 번호 순서대로 실행해야 합니다. (INSERT도 부모 값이 먼저 있어야 함)

| 순서 | 파일 | 부모 테이블 |
|---|---|---|
| 01 | 01_drone_status_code.sql | - |
| 02 | 02_area_code.sql | - |
| 03 | 03_weather_code.sql | - |
| 04 | 04_object_code.sql | - |
| 05 | 05_member.sql | - |
| 06 | 06_board.sql | member |
| 07 | 07_attachment.sql | board |
| 08 | 08_drone.sql | drone_status_code |
| 09 | 09_area.sql | area_code, drone |
| 10 | 10_image.sql | area |
| 11 | 11_detection.sql | image, object_code, weather_code |
| 12 | 12_log.sql | drone, area |
| 13 | 13_board_data.sql | member, board, drone (게시판 기본 데이터) |