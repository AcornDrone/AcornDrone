from enum import Enum

class UserGrade(Enum):
    """- BASIC : 최초가입
        - SILVER: 가입 후 50회 이상 로그인
        - GOLD: SILVER이면서 추천 30회 이상

    Args:
        Enum (_type_): _description_

    Raises:
        ValueError: _description_

    Returns:
        _type_: _description_
    """
    BASIC = (10,"일반 회원")
    SILVER = (20,"우수 회원")
    GOLD   = (30,"최우수 회원")
    
    def __init__(self, code:int, description:str):
        self.code = code
        self.description = description

    @classmethod
    def from_code(cls, code:int)->"UserGrade":
        """등급 코드로 Enum조회"""
        
        for grade in cls:
            if grade.code == code:
                return grade 
                
        raise ValueError(f'잘못된 회원 등급:{code}')        

    def next_grade(self)->"UserGrade | None":
        """ 다음 회원 등급 반환"""
        
        if self == UserGrade.BASIC:
            return UserGrade.SILVER
        
        elif self == UserGrade.SILVER:
            return UserGrade.GOLD
        
        return None
if __name__ == '__main__':
    
    grade=UserGrade.SILVER
    
    print(grade.name)
    print(grade.description)
    print(grade.code)
    print(grade.next_grade())
    
    #DB 등급 코드로 Enum조회
    print(UserGrade.from_code(10))
    
    # grade=UserGrade.SILVER    
    
    # if grade == UserGrade.BASIC:
    #     print("일반 회원")
    # elif grade == UserGrade.SILVER:
    #     print("우수 회원")
    # elif grade == UserGrade.GOLD:
    #     print("최우수 회원")        
        
    # # Enum 전체 항목 조회    
    # for u_grade in UserGrade:
    #     print(u_grade.name,u_grade.value)    
    