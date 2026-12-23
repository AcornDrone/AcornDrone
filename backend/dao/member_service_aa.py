"""기존 호출부 호환용. 새 서비스에서는 user_repository와 auth_dao를 직접 사용한다."""

from .auth_dao import AuthDAO
from .member_dao import MemberDAO
from .user_repository import UserRepository


class MemberService:
    def __init__(self):
        self.dao = MemberDAO()

    @staticmethod
    def _call(method, *args, write=False):
        from core.database import DBConnection

        with DBConnection.get_connection() as conn:
            result = method(conn, *args)
            if write:
                conn.commit()
            return result

    def do_retrieve(self, search):
        return self._call(self.dao.do_retrieve, search)

    def get_count(self):
        return self._call(self.dao.get_count)

    def do_select_one(self, member):
        return self._call(self.dao.do_select_one, member)

    def do_update(self, member):
        return self._call(self.dao.do_update, member, write=True)

    def do_save(self, member):
        fields = member if isinstance(member, dict) else vars(member)
        return self._call(lambda conn: AuthDAO().do_save(fields, conn), write=True)

    def do_delete(self, member):
        if not isinstance(member, str):
            data = member if isinstance(member, dict) else vars(member)
            member = data.get("member_no") or data["user_id"]
        return self._call(UserRepository().deactivate, member, write=True)
