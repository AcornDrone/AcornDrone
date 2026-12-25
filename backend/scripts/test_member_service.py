import pytest

from member_dao import MemberDAO
from member_service import MemberService
from member_dto import MemberDTO
from user_grade import UserGrade
from search_dto import SearchDTO

class TestMemberService:
    """ 회원관리 Service 테스트 클래스 """
    
    
    def teardown_method(self):
        """ 각 테스트 실행 후 실행 """
        print("\n----------teardown_method----------")
        
    def setup_method(self):
        """각 테스트 실행 전 실행
        1. MemberService
        2. MemberDTO 5명
           --------------------
           BASIC 유지
           BASIC -> SILVER 등업
           SILVER 유지
           SILVER -> GOLD 등업
           GOLD 유지 
           
           
        3. members = []
        """
        print("\n----------setup_method----------")
        
        # 1.
        self.service = MemberService()
        self.dao     = MemberDAO()
        
        #BASIC 유지
        self.member01  = MemberDTO(
                        user_id="user01",
                        name="홍길동01",
                        password="4321a",
                        login=49,
                        recommend=0,
                        grade=UserGrade.BASIC,
                        email="jamesol@paran.com",
                        reg_dt="2026/11/25",
                        no=0,
                        total_cnt=0
                    )
        #BASIC -> SILVER 등업
        self.member02  = MemberDTO(
                        user_id="user02",
                        name="홍길동02",
                        password="4321a",
                        login=50,
                        recommend=28,
                        grade=UserGrade.BASIC,
                        email="jamesol@paran.com",
                        reg_dt="2026/11/25",
                        no=0,
                        total_cnt=0
                    )                 
        # SILVER 유지
        self.member03  = MemberDTO(
                        user_id="user03",
                        name="홍길동03",
                        password="4321a",
                        login=51,
                        recommend=29,
                        grade=UserGrade.SILVER,
                        email="jamesol@paran.com",
                        reg_dt="2026/11/25",
                        no=0,
                        total_cnt=0
                    )         
        # SILVER -> GOLD
        self.member04  = MemberDTO(
                        user_id="user04",
                        name="홍길동04",
                        password="4321a",
                        login=61,
                        recommend=30,
                        grade=UserGrade.SILVER,
                        email="jamesol@paran.com",
                        reg_dt="2026/11/25",
                        no=0,
                        total_cnt=0
                    )            
        # GOLD
        self.member05  = MemberDTO(
                        user_id="user05",
                        name="홍길동05",
                        password="4321a",
                        login=100,
                        recommend=37,
                        grade=UserGrade.GOLD,
                        email="jamesol@paran.com",
                        reg_dt="2026/11/25",
                        no=0,
                        total_cnt=0
                    )         
        
        # 3
        members =[
            self.member01,
            self.member02,
            self.member03,
            self.member04,
            self.member05
        ]
        
    def same_member(self, org_member:MemberDTO, vs_member:MemberDTO):
        
        assert org_member.user_id == vs_member.user_id
        assert org_member.name == vs_member.name
        assert org_member.password == vs_member.password
        assert org_member.login    == vs_member.login
        assert org_member.recommend  == vs_member.recommend
        assert org_member.grade.code == vs_member.grade.code
        assert org_member.email    == vs_member.email   
       
               
    def test_do_save(self):
        """ 단건 등록 Commit 
        # 1. 전체 삭제
        # 2. 단건 등록
        # 3. 단건 조회
        # 4. 등록과 비교
        
        """     
        print("\n*****test_do_save*****")
           
        # 1. 전체 삭제
        self.service.do_delete(self.member01)
        assert self.service.get_count() == 0
        
        # 2. 단건 등록
        assert self.service.do_save(self.member01) == 1
        assert self.service.get_count() == 1
                
        # 3 
        out_member=self.service.do_select_one(self.member01)
        print("out_member:",out_member)
        print("self.member01:",self.member01)
        self.same_member(out_member,self.member01)
        
    def check_grade(self,member:MemberDTO,expected_grade:UserGrade):
        """회원 등급 검증

            Args:
                member (MemberDTO): 회원
            expected_grade (UserGrade): 예상 등급
        """
        
        # DB에서 회원 조회
        out_member=self.service.do_select_one(member)
        
        assert out_member is not None
        
        # 예상등급 실제 등급 비교
        assert out_member.grade == expected_grade
        
        print(f'{member.user_id}:{member.grade.name}->{out_member.grade.name}')
        
        
    
    def test_upgradeLevels(self):
        """회원 등급 승급 테스트
           BASIC 유지
           BASIC -> SILVER 등업
           SILVER 유지
           SILVER -> GOLD 등업
           GOLD 유지 
           1. 기존 테스트 회원 삭제
           2. 회원 5명 등록
           3. 회원 등급 승급
           4. 회원 등급 검증        
        """
        print("\n*****test_upgradeLevels*****")
        
        # 1.
        for member in self.members:
            #print(member)
            self.service.do_delete(member)
        
        # 2.
        for member in self.members:
            assert self.service.do_save(member) == 1
        
        # 2.1 회원 5명 등록 확인
        assert self.service.get_count() == 5
    
        # 3. 회원 등급 승급
        self.service.upgrade_levels()
    
        #BASIC 유지
        self.check_grade(self.member01, UserGrade.BASIC)
        
        #BASIC -> SILVER 등업
        self.check_grade(self.member02, UserGrade.SILVER)
        
        #SILVER 유지
        self.check_grade(self.member03, UserGrade.SILVER)
        
        #SILVER -> GOLD 등업
        self.check_grade(self.member04, UserGrade.GOLD)
        
        #GOLD 유지 
        self.check_grade(self.member05,UserGrade.GOLD)