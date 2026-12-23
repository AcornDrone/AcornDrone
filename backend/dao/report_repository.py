"""API 명세서의 모듈명 지원."""

from .report_dao import ReportDAO as ReportRepository  # (가칭)

find_page = ReportRepository().find_page
insert = ReportRepository().insert
update = ReportRepository().update
delete_by_id = ReportRepository().delete_by_id
