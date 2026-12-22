import oracledb
from core.database import DBConnection



# 세로 편집  : ALT+Shift 마우스로 세로 드래그
# 메서드 목록 : ctrl+Shift+o
# 현재 환면   : ctrl+\
# 특정 라인(줄) 번호로 이동:  ctrl + G , 라인번호
# 대소문자 변환: Ctrl + Shift + P
#              + Transform to Lowercase
#              + Transform to Uppercase


class AuthDAO:
    "로그인 DAO"
    @staticmethod
    def set_rowfactory(cursor):
        """컬럼명 추출, Tuple->Dictionary"""
        columns = [column[0].lower() for column in cursor.description]
        cursor.rowfactory = lambda *args: dict(zip(columns, args))

    def do_save(self, member: dict, conn: oracledb.Connection) -> int:
        """회원가입"""
        sql2 = """
        INSERT INTO member (
            member_no, password, name, rank,
            birth_dt, gender, unit_name, grade,
            approve_account, login_fail_cnt, account_lock, reg_dt, death_dt)
        VALUES (
            :member_no, :password, :name, :rank,
            :birth_dt, :gender, :unit_name, :grade,
            :approve_account, :login_fail_cnt, :account_lock, :reg_dt, :death_dt)
        """
        sql = """
        INSERT INTO member (
            member_no, password, name, gender, 
            unit_name, rank, birth_dt, grade,
            reg_dt, approve_account, login_fail_cnt, account_lock, death_dt)
        VALUES (
            :member_no, :password, :name, :gender, 
            :unit_name, :rank, :birth_dt, :grade,
            :reg_dt, :approve_account, :login_fail_cnt, :account_lock, :death_dt)
        """
        
        try:
            with conn.cursor() as cursor:
                cursor.execute(sql, member)
                return cursor.rowcount
                
        except oracledb.Error as e:
            print("회원가입 오류", e)
            raise
        
    def do_select_one(self, member_no: str, conn: oracledb.Connection) -> dict | None:
        """로그인 회원 단건 조회"""
        sql = """
            select member_no, password, name, grade, approve_account, login_fail_cnt, account_lock, death_dt
            from member
            where member_no = :member_no
            for update
            
            """
        try:
            with conn.cursor() as cursor:
                # 1. sql 실행
                cursor.execute(sql, {"member_no": member_no})
                # 2. dict 반환
                self.set_rowfactory(cursor)

                # 3. 결과 조회
                row = cursor.fetchone()
                
                return row
            
        except oracledb.Error as e:
            print("회원 조회 오류", e)
            raise
    
    def do_update(self, 
                  member_no:str,
                  login_fail_cnt: int,
                  account_lock: str,
                  conn: oracledb.Connection
                  ) -> int:
        sql = """
            update member
            set login_fail_cnt = :login_fail_cnt,
            account_lock = :account_lock
            where member_no = :member_no
        """
        
        try:
            with conn.cursor() as cursor:
                cursor.execute(sql, {
                    "member_no": member_no,
                    "login_fail_cnt": login_fail_cnt,
                    "account_lock": account_lock
                })
                return cursor.rowcount
        
        except oracledb.Error as e:
            print("로그인 상태 변경 오류", e)
            raise



# class AuthDAO2:
#     """회원관리 DAO"""
    
#     @staticmethod
#     def set_rowfactory(cursor):
#         """컬럼명 추출,Tuple -> Dictionary 변환 """
        
#         # 컬럼 메타데이터: 컬럼명 추출
#         columns = [ column[0].lower() for column in cursor.description]
#         print("columns:",columns)
#         # Tuple -> Dictionary 변환    
#         cursor.rowfactory = lambda *args: dict(zip(columns, args))
        
    
    
#     def save_all(self,save_count:int)->int:
#         """ row_count만큼 데이터 생성 """
#         sql = """
#             INSERT INTO MEMBER
#             select 'user'||level as user_id,
#                 '박지훈'||level as name,
#                 '4321a'as password,
#                 TRUNC(DBMS_RANDOM.VALUE(0,101)) login,
#                 TRUNC(DBMS_RANDOM.VALUE(0,61))  RECOMMEND,
#                 DECODE( MOD(LEVEL,3),0,10,
#                                     1,20,
#                                     2,30) as GRADE,
#                 'jihun'|| LEVEL || '@gmail.com' as EMAIL,
#                 SYSDATE+1 - trunc(level/60*60) as reg_dt
#             from DUAL
#             connect by level <=:save_count  
#         """
        
#         row_count = 0
#         with DBConnection.get_connection() as conn:
#             try:
#                 with conn.cursor() as cursor:
#                     print("# 2. Cursor 생성 cursor:", cursor)
#                     print("# 3. SQL: ", sql)
#                     print("# 3.1 save_count: ", save_count)
                    
#                     cursor.execute(sql,{"save_count": save_count})
                    
#                     row_count=cursor.rowcount
#                     print("# 3. 처리 건수 cursor.rowcount:", row_count)
                    
#                     conn.commit()    
#                     print("# 4 commit")
#             except oracledb.Error as e:
#                 print("데이터 베이스 오류:",e)
#                 if conn is not None:
#                     conn.rollback();
                
#                 raise    
        
#         return row_count
    
#     def delete_all(self)->int:
#         """회원전체 삭제
#         Return : int
#         """
#         sql = """
#             delete from member      
#         """
#         row_count = 0
#         with DBConnection.get_connection() as conn:            
#             try:
#                 # 1. 데이터 베이스 연결
#                 # 2. Cursor생성
#                 with conn.cursor() as cursor:
#                     print("# 2. Cursor 생성 cursor:", cursor)

#                     print("# 3. SQL: ", sql)

#                     # 3. SQL 실행
#                     cursor.execute(sql)

#                     row_count = cursor.rowcount
#                     print("# 3. 처리 건수 cursor.rowcount:", row_count)
#                     # 4. 트랜잭션 확정
#                     conn.commit()

#                     print("# 4 commit")

#             except oracledb.Error as e:
#                 print("데이터 베이스 오류:", e)
#                 if conn is not None:
#                     conn.rollback()
#                     print("rollback")
#                 raise 
                    

#         return row_count        
        
    
#     def do_retrieve(self, search: SearchDTO) -> list[AuthDTO]:
#         """회원 목록 페이징"""

#         # 회원 목록 리스트
#         members: list[AuthDTO] = []

#         # 페이징 파라미터 검증
#         if search.page_no < 1 or search.page_size < 1:
#             raise ValueError("페이지 번화와 크기는 1이상이어야 합니다.")

#         # 바인딩 변수 할당
#         params = {"page_size": search.page_size, "page_no": search.page_no}

#         # 동적 where 조건 생성
#         where_sql = ""

#         search_word = search.search_word  # 검색어

#         if search.search_div not in ("", "10", "20"):
#             raise ValueError("잘못된 검색 구분입니다.")

#         if search_word:
#             # 아이디 검색
#             if search.search_div == "10":
#                 where_sql = """
#                     WHERE user_id LIKE :search_word
#                 """

#                 params["search_word"] = search_word + "%"

#             # 이름 검색
#             elif search.search_div == "20":
#                 where_sql = """
#                     WHERE name LIKE :search_word
#                 """

#                 params["search_word"] = search_word + "%"

#         print("where_sql:", where_sql)
#         # 동적 sql 생성
#         sql = f"""
#             SELECT A.*,B.*
#             FROM(
#                 SELECT TT1.RNUM NO,
#                         TT1.user_id,
#                         tt1.name,
#                         tt1.password,
#                         tt1.login,
#                         tt1.recommend,
#                         tt1.grade,
#                         tt1.email,
#                         DECODE( TO_CHAR(SYSDATE,'YYYYMMDD'), TO_CHAR(tt1.reg_dt,'YYYYMMDD')
#                                                            , TO_CHAR(tt1.reg_dt,'HH24:MI')
#                                                            , TO_CHAR(tt1.reg_dt,'YYYY/MM/DD')) reg_dt
#                 FROM( 
#                     SELECT ROWNUM AS RNUM, T1.*
#                     FROM( 
#                         SELECT *
#                         FROM MEMBER
#                         {where_sql}
#                         ORDER BY reg_dt DESC
#                     )T1
#                     WHERE ROWNUM <=:page_size * (:page_no - 1) + :page_size
#                 )TT1
#                 WHERE RNUM >= :page_size * (:page_no - 1) + 1 
#             )A CROSS JOIN (
#                 SELECT COUNT(*) total_cnt
#                 FROM MEMBER
#                 {where_sql}
#             )B                
#         """

#         # 1. 데이터베이스 연결
#         with DBConnection.get_connection() as conn:
#             try:
#                 # 2. Cursor 생성
#                 with conn.cursor() as cursor:
#                     print("# 1. SQL:\n", sql)
#                     print("# 2. Param:", params)
#                     # 3. SQL 실행
#                     cursor.execute(sql, params)

#                     self.set_rowfactory(cursor)

#                     # 4. 조회결과
#                     rows = cursor.fetchall()

#                     # 4.1 AuthDTO 변환

#                     # 리스트 내포로 단순화
#                     # members = [  AuthDTO(**row) for row in rows]

#                     for row in rows:
#                         # AuthDTO 변환
#                         member = AuthDTO(
#                             no=row["no"],
#                             user_id=row["user_id"],
#                             name=row["name"],
#                             password=row["password"],
#                             login=row["login"],
#                             recommend=row["recommend"],
#                             grade=UserGrade.from_code(row["grade"]),
#                             email=row["email"],
#                             reg_dt=row["reg_dt"],
#                             total_cnt=row["total_cnt"]
#                         )
#                         members.append(member)

#                     print("# 3. 조회건수: ", len(members))
#             except oracledb.Error as e:
#                 print("데이터 베이스 오류: ", e)
#                 raise

#         return members

#     def get_all(self) -> list[AuthDTO]:
#         """전체 회원 조회"""
#         sql = """
#             select user_id,
#                 name,
#                 password, 
#                 login,
#                 recommend,
#                 grade,
#                 email,                
#                 to_char(
#                     reg_dt,
#                     'YYYY/MM/DD HH24:MI:SS'
#                 ) reg_dt
#             from member
#             order by user_id       
#        """
#         members: list[AuthDTO] = []
#         # 1. 데이터베이스 연결
#         with DBConnection.get_connection() as conn:
#             try:
#                 # 2. Cursor 생성
#                 with conn.cursor() as cursor:
#                     print("# 1. conn: ", conn)
#                     print("# 2. cursor: ", cursor)
#                     print("# 3. SQL: ", sql)

#                     # 3. SQL 실행
#                     cursor.execute(sql)

#                     self.set_rowfactory(cursor)

#                     # 4. 전체 결과 조회
#                     rows = cursor.fetchall()

#                     # 4.1 조회결과를 AuthDTO 변환
#                     for row in rows:
#                         # AuthDTO 변환
#                         member = AuthDTO(
#                             #no=row["no"],
#                             no=0,
#                             user_id=row["user_id"],
#                             name=row["name"],
#                             password=row["password"],
#                             login=row["login"],
#                             recommend=row["recommend"],
#                             grade=UserGrade.from_code(row["grade"]),
#                             email=row["email"],
#                             reg_dt=row["reg_dt"],
#                             total_cnt=0
#                             #total_cnt=row["total_cnt"]
#                         )

#                         # 리스트에 추가
#                         members.append(member)

#                     # 4.2 조회건수
#                     print(f"조회건수:{len(members)}")
#             except oracledb.Error as e:
#                 print("데이터 베이스 오류:", e)
#                 raise

#         return members

#     def get_count(self) -> int:
#         """전체 회원 수 조회"""
#         sql = """
#          SELECT COUNT(*) CNT 
#           FROM MEMBER
#         """

#         count = 0
#         # 1. 데이터베이스 연결
#         with DBConnection.get_connection() as conn:
#             try:
#                 # 2. Cursor 생성
#                 with conn.cursor() as cursor:
#                     print("# 1. conn: ", conn)
#                     print("# 2. cursor: ", cursor)
#                     print("# 3. SQL: ", sql)
#                     # 3. SQL 실행
#                     cursor.execute(sql)

#                     # 4.결과조회: 단건조회 : fetchone()
#                     row = cursor.fetchone()

#                     if row is not None:
#                         count = row[0]

#                     print("# 4. 전체회원수: ", count)
#             except oracledb.Error as e:
#                 print("데이터 베이스 오류:", e)
#                 raise

#         return count

#     def do_update(self, member: AuthDTO) -> int:
#         """회원수정"""
#         sql = """
#             update member
#             set
#              name = :name
#             ,password = :password
#             ,login = :login
#             ,recommend = :recommend
#             ,grade = :grade
#             ,email = :email
#             ,reg_dt = SYSDATE
#             where user_id = :user_id
#         """
#         row_count = 0
#         with DBConnection.get_connection() as conn:
#             try:
#                 # 1. 데이터 베이스 연결
#                 # 2. Cursor생성
#                 with conn.cursor() as cursor:
#                     print("# 3. SQL: ", sql)
#                     print("# 3.1 Param member: ", member)

#                     # 3. SQL 실행
#                     cursor.execute(
#                         sql,
#                         {
#                             "user_id": member.user_id,
#                             "name": member.name,
#                             "password": member.password,
#                             "login": member.login,
#                             "recommend": member.recommend,
#                             "grade": member.grade.code,
#                             "email": member.email,
#                         },
#                     )

#                     row_count = cursor.rowcount
#                     print("# 3. 처리 건수 cursor.rowcount:", row_count)
#                     # 4. 트랜잭션 확정
#                     conn.commit()
#                     print("# 4 commit")
#             except oracledb.Error as e:
#                 print("데이터 베이스 오류:", e)
#                 if conn is not None:
#                     conn.rollback()
#                     print("rollback")
                    
#                 raise     

#         return row_count

#     def do_delete(self, member: AuthDTO) -> int:
#         """회원 삭제"""
#         sql = """
#             delete from member 
#             where user_id = :user_id        
#         """
#         row_count = 0
#         with DBConnection.get_connection() as conn:            
#             try:
#                 # 1. 데이터 베이스 연결
#                 # 2. Cursor생성
#                 with conn.cursor() as cursor:
#                     print("# 2. Cursor 생성 cursor:", cursor)

#                     print("# 3. SQL: ", sql)
#                     print("# 3.1 Param member: ", member)

#                     # 3. SQL 실행
#                     cursor.execute(sql, {"user_id": member.user_id})

#                     row_count = cursor.rowcount
#                     print("# 3. 처리 건수 cursor.rowcount:", row_count)
#                     # 4. 트랜잭션 확정
#                     conn.commit()

#                     print("# 4 commit")

#             except oracledb.Error as e:
#                 print("데이터 베이스 오류:", e)
#                 if conn is not None:
#                     conn.rollback()
#                     print("rollback")
#                 raise 
                    

#         return row_count

#     def do_select_one(self, member: AuthDTO) -> AuthDTO | None:
#         """회원 단건 조회"""

#         sql = """
#             select user_id,
#                 name,
#                 password,
#                 login,
#                 recommend,
#                 grade,
#                 email,
#                 TO_CHAR(reg_dt,'YYYY-MM-DD HH24:MI:SS') reg_dt
#             from member
#             where user_id = :user_id       
#         """
#         out_member = None  # AuthDTO
#         with DBConnection.get_connection() as conn:
#             try:
#                 with conn.cursor() as cursor:
#                     # 3. SQL 실행
#                     print("# 3. SQL: ", sql)
#                     cursor.execute(sql, {"user_id": member.user_id})

#                     self.set_rowfactory(cursor)
                    
#                     # 4. 결과 조회
#                     row = cursor.fetchone()

#                     if row is None:
#                         return None;
                    
                    
#                     # 4.1 조회결과 : row-> AuthDTO
#                     #Dictionary Unpacking
#                     #out_member = AuthDTO(**row)
                    
#                     out_member = AuthDTO(
#                         user_id=row['user_id'], 
#                         name=row['name'], 
#                         password=row['password'], 
#                         login=row['login'], 
#                         recommend=row['recommend'], 
#                         grade=UserGrade.from_code(row['grade']),
#                         email=row['email'], 
#                         reg_dt=row['reg_dt']
#                     )
#                     print("4.1 조회결과 : row-> AuthDTO\n", out_member)


#             except oracledb.Error as e:
#                 print("데이터 베이스 오류:", e)
#                 raise 

#         return out_member

#     def do_save(self, member: AuthDTO) -> int:
#         """회원등록"""
#         sql = """
#              insert into member (
#                 user_id,
#                 name,
#                 password,
#                 login,
#                 recommend,
#                 grade,
#                 email,
#                 reg_dt
#                 ) values
#                 ( :user_id,
#                 :name,
#                 :password,
#                 :login,
#                 :recommend,
#                 :grade,
#                 :email,
#                 SYSDATE ) 
#         """

#         row_count = 0
#         with DBConnection.get_connection() as conn:
#             try:
#                 with conn.cursor() as cursor:
#                     print("# 3. SQL: ", sql)

#                     # 3. SQL 실행
#                     cursor.execute(
#                         sql,
#                         {
#                             "user_id": member.user_id,
#                             "name": member.name,
#                             "password": member.password,
#                             "login": member.login,
#                             "recommend": member.recommend,
#                             "grade": member.grade.code,
#                             "email": member.email,
#                         },
#                     )
#                     row_count = cursor.rowcount
#                     print("# 3. 처리 건수cursor.rowcount:", row_count)

#                     # 4. 트랜잭션 확정
#                     conn.commit()

#                     print("# 4 commit")

#             except oracledb.Error as e:
#                 print("데이터 베이스 오류:", e)
#                 if conn is not None:
#                     conn.rollback()
#                     print("rollback")
                
#                 raise    

#         return row_count

        
        


if __name__ == "__main__":
    print("AuthDAO")
    dao = AuthDAO()

    # member = AuthDTO(
    #     no=1,
    #     total_cnt=1004,
    #     user_id="user01",
    #     name="홍길동",
    #     password="4321a",
    #     reg_dt="",
    # )
    # search = SearchDTO(page_no=1, page_size=10, search_div="", search_word="")

    # do_retreive()
    # members = dao.do_retrieve(search)
    # for member in members:
        # print(member)

    # # 0. 회원삭제
    # result = dao.do_delete(member)
    # if result == 1:
    #     print("단건 삭제 성공")
    # else:
    #     print("단건 삭제 실패")

    # # 1. 회원등록
    # result = dao.do_save(member)

    # if result == 1:
    #     print("단건 등록 성공")
    # else:
    #     print("단건 등록 실패!")

    # # 2. 회원 단건 조회
    # out_member = dao.do_select_one(member)

    # if out_member is not None:
    #     print("회원 조회 성공:", out_member)
    # else:
    #     print("회원 조회 실패 member:", member)
