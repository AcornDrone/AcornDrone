-- do_select_one
select member_no, password, name, grade, approve_account, login_fail_cnt, account_lock, death_dt
from member
where member_no = :member_no
for update