import pytest

from uuid import uuid4

from member_dao import MemberDAO
from member_dto import MemberDTO
from user_grade import UserGrade
from search_dto import SearchDTO

class TestMemberDao:
    """ 회원관리 DAO 테스트 클래스 """
    #@pytest.mark.skip
    def test_do_retrieve(self):
        """목록 조회: paging
        # 1. 전체데이터 삭제
        # 1.1 전체 건수 확인
        # 2. 1004 입력
        # 3. 목록조회: 10건
        """
        
        # 1.
        self.dao.delete_all()
        
        # 1.1 전체 건수
        assert self.dao.get_count() == 0
        
        # 2.
        save_count = 1004
        assert self.dao.save_all(save_count) == save_count
        
        search = SearchDTO(page_no=1, page_size=10, search_div="", search_word="")
        # 3. 
        members = self.dao.do_retrieve(search)
        assert len(members) == 10
        
    
    #@pytest.mark.skip
    def test_do_delete(self):
        """단건 삭제
        1. 단건등록
        1.1 전체회원 count
        2. 단건삭제
        2.1 전체회원 count
        """
        
        # 1.
        assert self.dao.do_save(self.member) == 1
        
        # 2.
        assert self.dao.get_count() == 1
        
        # 3. 
        assert self.dao.do_delete(self.member) == 1
        
        # 4.
        assert self.dao.get_count() == 0
    
    #@pytest.mark.skip
    def test_get_all(self):
        """전체 회원 조회
        # 1. 등록전 회원 수
        # 2. 테스트회원 3명 순선대로 등록
        # 3. 전체 회원 조회
        # 4. 반환타입 검증
        # 5. 길이확인
        """
        # 1.
        before_count=self.dao.get_count()        
        # 2.
        before_count+=self.dao.do_save(self.member)
        assert before_count == 1
        
        before_count+=self.dao.do_save(self.member02)
        assert before_count == 2       
        
        before_count+=self.dao.do_save(self.member03)
        assert before_count == 3            
    
        # 3
        members=self.dao.get_all()

        # 4
        assert isinstance(members, list)

        # 5
        for member  in members:
            print(member)
            assert isinstance(member, MemberDTO)

        # 6 등록 인원수 검증
        assert len(members) == self.dao.get_count()

        # 7 데이터 비교: user_id, name, password

        self.same_member(members[0], self.member)
        self.same_member(members[1], self.member02)
        self.same_member(members[2], self.member03)
    
    def same_member(self, org_member:MemberDTO, vs_member:MemberDTO):
        
        assert org_member.user_id == vs_member.user_id
        assert org_member.name == vs_member.name
        assert org_member.password == vs_member.password
        assert org_member.login    == vs_member.login
        assert org_member.recommend  == vs_member.recommend
        assert org_member.grade.code == vs_member.grade.code
        assert org_member.email    == vs_member.email        
         
    
        
    
    #@pytest.mark.skip
    def test_get_count(self):
        """ 전체 회원 수 조회 : 다건등록"""
        print("\n*****test_get_count*****")
        
        # 1. 등록전 회원수
        before_count = self.dao.get_count()
        
        assert before_count == 0
        
        
        # 2. 테스트회원 등록
        before_count += self.dao.do_save(self.member)
        assert before_count == 1
        
        before_count += self.dao.do_save(self.member02)
        assert before_count == 2
    
        before_count += self.dao.do_save(self.member03)
        assert before_count == 3
    
    #@pytest.mark.skip
    def test_do_update(self):
        """회원수정 테스트
        1. 단건등록
        2. 단건조회
        3. 조회 데이터 수정
        4. update
        5. 단건조회
        6. update데이터 비교
        
        """
        # 1. 
        assert self.dao.do_save(self.member) == 1
        
        # 2.
        out_member=self.dao.do_select_one(self.member) 
        assert out_member is not None
        
        # 3. 조회 데이터 수정
        out_member.name = out_member.name+"_수정"
        out_member.password = out_member.password+"_U"
        out_member.login    = out_member.login+20
        out_member.recommend= out_member.recommend+30
        out_member.grade    = UserGrade.GOLD
        out_member.email    = out_member.email+"_U"
        
        # 4.
        assert self.dao.do_update(out_member) == 1
    
        # 5.
        modify_member=self.dao.do_select_one(out_member)
        #print('modify_member:\n',modify_member)
        assert modify_member is not None
        
        # 6.
        self.same_member(modify_member,out_member)
    
    
    #@pytest.mark.skip
    def test_do_select_one(self):
        """
        단건조회
        1. 단건등록
        2. 단건조회
        3. 등록데이터 조회 데이터 비교
        
        """
        # 1.
        assert self.dao.do_save(self.member) == 1
        
        # 2.
        out_member=self.dao.do_select_one(self.member)
        print("="*50)
        print("out_member:",out_member)
        
        assert out_member is not None
        
        # 3.
        self.same_member(out_member,self.member)
        
      
    #@pytest.mark.skip
    def test_do_save(self):
        """회원등록"""
        print("\n*****test_do_save*****")
        
        result=self.dao.do_save(self.member)
        print("result:",result)
        
        assert result == 1
    
    
    @classmethod
    def setup_class(cls):
        """클래스 테스트 시작 전 1회 실행"""
        print("\n===========setup_class===========")
        
    @classmethod
    def teardown_class(cls):
        """클래스 테스트 종료 후 1회 실행"""  
        print("\n===========teardown_class===========")   
        
    def setup_method(self):
        """각 테스트 실행 전 실행"""     
        print("\n----------setup_method----------")
        
        self.dao     = MemberDAO()
        self.member  = MemberDTO(
                        user_id="user01",
                        name="홍길동",
                        password="4321a",
                        login=1,
                        recommend=0,
                        grade=UserGrade.BASIC,
                        email="jihun1559@gmail.com",
                        reg_dt="2026/11/25",
                        no=0,
                        total_cnt=0,
                    )
        self.member02= MemberDTO(
                        user_id="user02",
                        name="홍길동02",
                        password="4321a",
                        login=1,
                        recommend=0,
                        grade=UserGrade.BASIC,
                        email="jihun1559@gmail.com",
                        reg_dt="2026/11/25",
                        no=0,
                        total_cnt=0,
                    ) 
        self.member03= MemberDTO(
                        user_id="user03",
                        name="홍길동03",
                        password="4321a",
                        login=1,
                        recommend=0,
                        grade=UserGrade.BASIC,
                        email="jihun1559@naver.com",
                        reg_dt="2026/11/25",
                        no=0,
                        total_cnt=0,
                    ) 
        
        # print(f"user_{uuid4()}")
        # print(f"user_{uuid4().hex}")
        # print(f"user_{uuid4().hex[:12]}") # user_7600c25d8a11
        #이전 테스트 데이터 삭제
        self.dao.delete_all()
        
    def teardown_method(self):
         """각 테스트 실행 후 실행"""          
         print("\n----------teardown_method----------") 
         
         #이전 테스트 데이터 삭제
         self.dao.delete_all()