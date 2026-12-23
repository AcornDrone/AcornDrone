
from db_connection import DBConnection
from member_dao import MemberDAO
from member_dto import MemberDTO
from search_dto import SearchDTO

from user_grade import UserGrade

class MemberService:
    """ 회원관리 서비스:데이터 관리 및 비즈니스 로직을 담당 """
    
    def __init__(self):
        self.dao = MemberDAO()
        
    
    def do_retrieve(self,search:SearchDTO)->list[MemberDTO]:
        """회원 목록 페이징

        Args:
            search (SearchDTO): 페이징 + 검색 조건

        Returns:
            list[MemberDTO]: 회원 목록 list
        """
        
        with DBConnection.get_connection() as conn:
            return self.dao.do_retrieve(conn,search)
        
        
        
    def get_count(self)->int:
        """전체 회원 수 조회

        Returns:
            int: 전체 회원 수
        """
        
        with DBConnection.get_connection() as conn:
            return self.dao.get_count(conn)
        
        
    def do_update(self, member:MemberDTO)->int:
        """회원 단건 수정 

        Args:
            member (MemberDTO): 회원 DTO

        Returns:
            int: 수정 건수
        """
        with DBConnection.get_connection() as conn:
            conn.autocommit = False
            
            try:
                result=self.dao.do_update(conn, member)
                
                conn.commit()
                
                return result
            except Exception:
                conn.rollback()
                raise    
        
        
        
    def do_delete(self,member:MemberDTO)->int:
        """회원 단건 삭제

        Args:
            member (MemberDTO): 회원 DTO

        Returns:
            int: 삭제 회원 건수
        """
        
        with DBConnection.get_connection() as conn:
            conn.autocommit = False
            try:
                result=self.dao.do_delete(conn,member)
                
                conn.commit()
                
                return result
                
            except Exception:
                conn.rollback()
                raise    
            
        
        
    
    def do_select_one(self, member:MemberDTO)->MemberDTO | None:
        """회원 단건 조회"""
        
        with DBConnection.get_connection() as conn:
            return self.dao.do_select_one(conn, member)
        
        
        
    def do_save(self, member:MemberDTO)->int:
           """ 회원 등록 """
           
           with DBConnection.get_connection() as conn:
               conn.autocommit = False
               
               try:
                   result=self.dao.do_save(conn,member)
                   
                   conn.commit()
                   
                   return result
               except Exception:
                   conn.rollback()
                   raise     
               
    def can_upgrade_level(self, member:MemberDTO)->bool:
        """회원 등급 승급 가능 여부 판단

        Args:
            member (MemberDTO): 회원

        Returns:
            bool: True(승급 대상)/False(승급 비대상)
        """

        if member.grade == UserGrade.BASIC:
            return member.login >= self.MIN_LOGIN_FOR_SILVER
        
        elif member.grade == UserGrade.SILVER:
            return member.recommend >= self.MIN_RECOMMEND_FOR_GOLD
        
        elif member.grade == UserGrade.GOLD:
            return False
        
        else:
            return False
        
    def upgrade_level(self, conn, member:MemberDTO) -> None:
        """ 개별 회원의 등급을 한 단계 승급 합니다."""

        # Next등급
        member.upgrade_level()    
        
        # 회원 등급 변경
        self.dao.do_update(conn, member)
        
            
        
    def upgrade_levels(self):
        """전체 회원 등급 승급
        1. 전체 회원 조회
        2. 등업 대상 선정
        3. 등업 한다.
        --4. 등업 대상자 email 전송
        """

        with DBConnection.get_connection() as conn:
            try:
                members = self.dao.get_all(conn)
                
                for member in members:
                    if self.can_upgrade_level(member):
                        self.upgrade_level(conn,member)
                        
                conn.commit()           
            except Exception:
                conn.rollback()
                raise    