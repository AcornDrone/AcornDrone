"""API-18,19,34~36."""

from ._board import AdminBoard


class NoticeRepository(AdminBoard):  # (가칭)
    kind = "공지"

    def find_by_id(self, conn, notice_id):
        return super().find_by_id(conn, notice_id)

    def update(self, conn, notice_id, title=None, content=None):
        return super().update(conn, notice_id, title, content)

    def delete_by_id(self, conn, notice_id):
        return super().delete_by_id(conn, notice_id)


_repo = NoticeRepository()
find_page = _repo.find_page
find_by_id = _repo.find_by_id
insert = _repo.insert
update = _repo.update
delete_by_id = _repo.delete_by_id
