from uuid import uuid4

import oracledb
from fastapi import HTTPException

from core.database import DBConnection
from dao.admin_dao import AdminDAO
from dao.dashboard_dao import DashboardDAO
from dao.drone_dao import DroneDAO
from dao.faq_dao import FAQDAO
from dao.notice_dao import NoticeDAO
from dao.report_dao import ReportDAO
from schema.admin_schemas import *
from service import auth_service

PAGE_SIZE = 10


#=============================
# 1. 회원
#=============================
def get_users(status, keyword, page: int) -> UsersResponse:
    """회원 목록과 상태별 회원 수"""
    try:
        with DBConnection.get_connection() as conn:
            users = AdminDAO.get_users(conn, status, keyword, page, PAGE_SIZE)
            counts = AdminDAO.count_users(conn)

            return UsersResponse(
                users=users["items"],
                counts=counts,
                total=users["total"],
                page=users["page"],
                page_size=users["page_size"],
            )
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")


def select_user(user_id: str) -> UserDetail:
    """회원 상세"""
    try:
        with DBConnection.get_connection() as conn:
            user = AdminDAO.select_user(conn, user_id)
            if user is None:
                raise HTTPException(status_code=404, detail="회원을 찾을 수 없습니다.")

            return UserDetail(**user)
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")


def approve_user(user_id: str) -> AdminResponse:
    """가입 승인. 승인 대기 회원만 가능"""
    try:
        with DBConnection.get_connection() as conn:
            user = AdminDAO.select_user(conn, user_id)
            if user is None:
                raise HTTPException(status_code=404, detail="회원을 찾을 수 없습니다.")

            if user["status"] != "pending":
                raise HTTPException(status_code=409, detail="승인 대기 중인 회원이 아닙니다.")

            if AdminDAO.approve_user(conn, user_id) != 1:
                conn.rollback()
                raise HTTPException(status_code=503, detail="가입 승인에 실패했습니다.")

            conn.commit()
            return AdminResponse(success=True, message="가입을 승인했습니다.")
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")


def lock_user(user_id: str, data: LockUserRequest, member_no: str) -> AdminResponse:
    """회원 잠금. member_no는 로그인한 관리자의 군번"""
    if user_id == member_no:
        raise HTTPException(status_code=409, detail="본인 계정은 잠글 수 없습니다.")

    try:
        with DBConnection.get_connection() as conn:
            user = AdminDAO.select_user(conn, user_id)
            if user is None:
                raise HTTPException(status_code=404, detail="회원을 찾을 수 없습니다.")

            # 최고관리자는 최고관리자만 잠글 수 있다
            admin = AdminDAO.select_user(conn, member_no)
            if user["grade"] == "super" and (admin is None or admin["grade"] != "super"):
                raise HTTPException(status_code=403, detail="최고관리자는 잠글 수 없습니다.")

            if user["status"] == "locked":
                raise HTTPException(status_code=409, detail="이미 잠긴 회원입니다.")

            if AdminDAO.lock_user(conn, user_id, data.death_dt) != 1:
                conn.rollback()
                raise HTTPException(status_code=503, detail="회원 잠금에 실패했습니다.")

            # 저장한 뒤 그 회원의 로그인을 끊는다 (auth_service의 5회 실패 잠금과 같은 방식)
            with auth_service._lock:
                conn.commit()
                for jti, (owner, _) in list(auth_service._sessions.items()):
                    if owner == user_id:
                        del auth_service._sessions[jti]

            return AdminResponse(success=True, message="회원을 잠갔습니다.")
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")


def unlock_user(user_id: str) -> AdminResponse:
    """잠금 해제. 로그인 실패 횟수와 사망일자도 지운다"""
    try:
        with DBConnection.get_connection() as conn:
            user = AdminDAO.select_user(conn, user_id)
            if user is None:
                raise HTTPException(status_code=404, detail="회원을 찾을 수 없습니다.")

            if user["status"] != "locked":
                raise HTTPException(status_code=409, detail="잠긴 회원이 아닙니다.")

            if AdminDAO.unlock_user(conn, user_id) != 1:
                conn.rollback()
                raise HTTPException(status_code=503, detail="잠금 해제에 실패했습니다.")

            conn.commit()
            return AdminResponse(success=True, message="잠금을 해제했습니다.")
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")


#=============================
# 2. 드론
#=============================
def create_drone(data: CreateDroneRequest) -> CreateDroneResponse:
    """드론 등록. 작전지를 고르면 바로 배치한다"""
    # 드론 번호는 DB에 저장된 것과 같은 소문자 32자
    drone_id = uuid4().hex
    try:
        with DBConnection.get_connection() as conn:
            if data.area_id is not None:
                area = DroneDAO.select_area(conn, data.area_id)
                if area is None:
                    raise HTTPException(status_code=404, detail="작전지를 찾을 수 없습니다.")
                if area["drone_id"] is not None:
                    raise HTTPException(status_code=409, detail="이미 배치된 드론이 존재합니다.")

            if AdminDAO.create_drone(conn, drone_id, data.drone_name, data.status) != 1:
                conn.rollback()
                raise HTTPException(status_code=503, detail="드론 등록에 실패했습니다.")

            if data.area_id is not None:
                # 그 사이 다른 드론이 배치되었으면 등록도 취소한다
                if DroneDAO.update_area(conn, drone_id, data.area_id) != 1:
                    conn.rollback()
                    raise HTTPException(status_code=409, detail="이미 배치된 드론이 존재합니다.")

            conn.commit()
            return CreateDroneResponse(success=True, message="드론을 등록했습니다.", drone_id=drone_id)
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")


def update_drone(drone_id: str, data: UpdateDroneRequest) -> AdminResponse:
    """드론 상태 변경"""
    try:
        with DBConnection.get_connection() as conn:
            if AdminDAO.update_drone(conn, drone_id, data.status) != 1:
                conn.rollback()
                raise HTTPException(status_code=404, detail="기체를 찾을 수 없습니다.")

            conn.commit()
            return AdminResponse(success=True, message="드론 상태를 변경했습니다.")
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")


def delete_drone(drone_id: str) -> AdminResponse:
    """드론 삭제. 미사용(0) 드론만 가능하고 작전지도 함께 비운다"""
    try:
        with DBConnection.get_connection() as conn:
            drone = DashboardDAO.select_main_drone(conn, drone_id)
            if drone is None:
                raise HTTPException(status_code=404, detail="기체를 찾을 수 없습니다.")

            if drone["status"] != 0:
                raise HTTPException(status_code=409, detail="미사용 상태의 드론만 삭제할 수 있습니다.")

            DroneDAO.clear_area(conn, drone_id)
            if AdminDAO.delete_drone(conn, drone_id) != 1:
                conn.rollback()
                raise HTTPException(status_code=503, detail="드론 삭제에 실패했습니다.")

            conn.commit()
            return AdminResponse(success=True, message="드론을 삭제했습니다.")
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")


#=============================
# 3. 작전지
#=============================
def get_areas() -> AreasResponse:
    """작전지 목록"""
    try:
        with DBConnection.get_connection() as conn:
            areas = AdminDAO.get_areas(conn)
            return AreasResponse(areas=areas, total=len(areas))
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")


def create_area(data: AreaRequest) -> CreateAreaResponse:
    """작전지 등록. 이름은 area_code에, 나머지는 area에 넣는다"""
    try:
        with DBConnection.get_connection() as conn:
            if AdminDAO.select_area_name(conn, data.area_name) is not None:
                raise HTTPException(status_code=409, detail="이미 등록된 작전지 이름입니다.")

            area_id = AdminDAO.select_next_area_id(conn)["area_id"]
            if (AdminDAO.create_area_code(conn, area_id, data.area_name) != 1
                    or AdminDAO.create_area(conn, area_id, data.area_info) != 1):
                conn.rollback()
                raise HTTPException(status_code=503, detail="작전지 등록에 실패했습니다.")

            conn.commit()
            return CreateAreaResponse(success=True, message="작전지를 등록했습니다.", area_id=area_id)
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")


def update_area(area_id: int, data: AreaRequest) -> AdminResponse:
    """작전지 이름과 설명 수정"""
    try:
        with DBConnection.get_connection() as conn:
            if DroneDAO.select_area(conn, area_id) is None:
                raise HTTPException(status_code=404, detail="작전지를 찾을 수 없습니다.")

            # 자기 이름을 그대로 보내는 것은 허용한다
            same = AdminDAO.select_area_name(conn, data.area_name)
            if same is not None and same["area_id"] != area_id:
                raise HTTPException(status_code=409, detail="이미 등록된 작전지 이름입니다.")

            if (AdminDAO.update_area_code(conn, area_id, data.area_name) != 1
                    or AdminDAO.update_area(conn, area_id, data.area_info) != 1):
                conn.rollback()
                raise HTTPException(status_code=503, detail="작전지 수정에 실패했습니다.")

            conn.commit()
            return AdminResponse(success=True, message="작전지를 수정했습니다.")
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")


def delete_area(area_id: int) -> AdminResponse:
    """작전지 삭제. 드론이 배치된 곳은 409"""
    try:
        with DBConnection.get_connection() as conn:
            if DroneDAO.select_area(conn, area_id) is None:
                raise HTTPException(status_code=404, detail="작전지를 찾을 수 없습니다.")

            if AdminDAO.delete_area(conn, area_id) != 1:
                conn.rollback()
                raise HTTPException(status_code=409, detail="드론이 배치된 작전지는 삭제할 수 없습니다.")

            conn.commit()
            return AdminResponse(success=True, message="작전지를 삭제했습니다.")
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")


#=============================
# 4. 공지사항
#=============================
def create_notice(data: BoardRequest, member_no: str) -> AdminResponse:
    """공지사항 등록. 작성자는 로그인한 관리자"""
    try:
        with DBConnection.get_connection() as conn:
            if AdminDAO.create_board(conn, member_no, NoticeDAO.BOARD_TYPE, data.title, data.content) != 1:
                conn.rollback()
                raise HTTPException(status_code=503, detail="공지사항 등록에 실패했습니다.")

            conn.commit()
            return AdminResponse(success=True, message="공지사항을 등록했습니다.")
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")


def update_notice(notice_id: int, data: BoardRequest) -> AdminResponse:
    """공지사항 수정"""
    try:
        with DBConnection.get_connection() as conn:
            if AdminDAO.update_board(conn, notice_id, NoticeDAO.BOARD_TYPE, data.title, data.content) != 1:
                conn.rollback()
                raise HTTPException(status_code=404, detail="공지사항이 존재하지 않습니다.")

            conn.commit()
            return AdminResponse(success=True, message="공지사항을 수정했습니다.")
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")


def delete_notice(notice_id: int) -> AdminResponse:
    """공지사항 삭제"""
    try:
        with DBConnection.get_connection() as conn:
            if AdminDAO.delete_board(conn, notice_id, NoticeDAO.BOARD_TYPE) != 1:
                conn.rollback()
                raise HTTPException(status_code=404, detail="공지사항이 존재하지 않습니다.")

            conn.commit()
            return AdminResponse(success=True, message="공지사항을 삭제했습니다.")
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")


#=============================
# 5. FAQ
#=============================
def create_faq(data: BoardRequest, member_no: str) -> AdminResponse:
    """FAQ 등록. 작성자는 로그인한 관리자"""
    try:
        with DBConnection.get_connection() as conn:
            if AdminDAO.create_board(conn, member_no, FAQDAO.BOARD_TYPE, data.title, data.content) != 1:
                conn.rollback()
                raise HTTPException(status_code=503, detail="FAQ 등록에 실패했습니다.")

            conn.commit()
            return AdminResponse(success=True, message="FAQ를 등록했습니다.")
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")


def update_faq(faq_id: int, data: BoardRequest) -> AdminResponse:
    """FAQ 수정"""
    try:
        with DBConnection.get_connection() as conn:
            if AdminDAO.update_board(conn, faq_id, FAQDAO.BOARD_TYPE, data.title, data.content) != 1:
                conn.rollback()
                raise HTTPException(status_code=404, detail="FAQ가 존재하지 않습니다.")

            conn.commit()
            return AdminResponse(success=True, message="FAQ를 수정했습니다.")
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")


def delete_faq(faq_id: int) -> AdminResponse:
    """FAQ 삭제"""
    try:
        with DBConnection.get_connection() as conn:
            if AdminDAO.delete_board(conn, faq_id, FAQDAO.BOARD_TYPE) != 1:
                conn.rollback()
                raise HTTPException(status_code=404, detail="FAQ가 존재하지 않습니다.")

            conn.commit()
            return AdminResponse(success=True, message="FAQ를 삭제했습니다.")
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")


#=============================
# 6. 작전 상황 보고
#=============================
def delete_report(report_id: int) -> AdminResponse:
    """보고서 삭제. 관리자는 다른 사람의 글도 지울 수 있다"""
    try:
        with DBConnection.get_connection() as conn:
            if AdminDAO.delete_board(conn, report_id, ReportDAO.BOARD_TYPE) != 1:
                conn.rollback()
                raise HTTPException(status_code=404, detail="보고서가 존재하지 않습니다.")

            conn.commit()
            return AdminResponse(success=True, message="보고서를 삭제했습니다.")
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")
