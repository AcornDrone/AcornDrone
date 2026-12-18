from dataclasses import dataclass
from dto import DTO
from user_grade import UserGrade



@dataclass
class MemberDTO(DTO):
    """회원정보 전달 객체
    @dataclass : __init__(), __repr__(),__eq__()등을 자동으로 생성
    """
    user_id: str = ""
    name: str    = ""
    password: str | None = ""
    login: int = 0
    recommend: int = 0
    grade: UserGrade = UserGrade.BASIC
    email: str | None = None
    reg_dt: str = ""

    def upgrade_level(self)->None:
        """ 현재 회원의 등급을 한 단계 변경 """
        next_grade=self.grade.next_grade()
        
        if next_grade is None:
            raise ValueError("더 이상 승급할 수 없습니다.")
        
        self.grade = next_grade

if __name__ == "__main__":
    member = MemberDTO(
        user_id="user01",
        name="홍길동",
        password="4321a",
        login=1,
        recommend=0,
        grade=UserGrade.BASIC,
        email="jamesol@paran.com",
        reg_dt="2026/11/25",
        no=1,
        total_cnt=1004,
    )

    print("member:", member)
    print(member.grade)
    print(member.grade.code)
    print(member.user_id)
    print(member.no)
    print(member.total_cnt)
