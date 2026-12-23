"""API-20,21,37~39."""

from ._board import AdminBoard


class FaqRepository(AdminBoard):  # (가칭)
    kind = "FAQ"
    columns = "b.board_id AS id,b.title AS question,b.content AS answer"

    def find_by_id(self, conn, faq_id):
        return super().find_by_id(conn, faq_id)

    def insert(self, conn, member_no, question, answer):
        return super().insert(conn, member_no, question, answer)

    def update(self, conn, faq_id, question=None, answer=None):
        return super().update(conn, faq_id, question, answer)

    def delete_by_id(self, conn, faq_id):
        return super().delete_by_id(conn, faq_id)


_repo = FaqRepository()
find_page = _repo.find_page
find_by_id = _repo.find_by_id
insert = _repo.insert
update = _repo.update
delete_by_id = _repo.delete_by_id
