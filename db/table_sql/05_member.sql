-- =====================================================================
-- 05. member (회원)
-- 실행 계정: detection
-- =====================================================================

CREATE TABLE member (
    member_no        VARCHAR2(11)    NOT NULL,
    password         VARCHAR2(255)   NOT NULL,
    grade            VARCHAR2(5)     DEFAULT 'user' NOT NULL,
    approve_account  CHAR(1)         DEFAULT 'N' NOT NULL,
    account_lock     CHAR(1)         DEFAULT 'N' NOT NULL,
    login_fail_cnt   NUMBER(1)       DEFAULT 0   NOT NULL,
    name             NVARCHAR2(20)   NOT NULL,
    unit_name        NVARCHAR2(8)    NOT NULL,
    rank             NVARCHAR2(10)   NOT NULL,
    gender           CHAR(1)         NOT NULL,
    birth_dt         DATE            NOT NULL,
    reg_dt           DATE            DEFAULT SYSDATE NOT NULL,
    death_dt         DATE,
    CONSTRAINT pk_member PRIMARY KEY (member_no),
    CONSTRAINT ck_member_grade   CHECK (grade IN ('super', 'admin', 'user')),
    CONSTRAINT ck_member_approve CHECK (approve_account IN ('Y', 'N')),
    CONSTRAINT ck_member_lock    CHECK (account_lock IN ('Y', 'N')),
    CONSTRAINT ck_member_gender  CHECK (gender IN ('M', 'F'))
);
COMMENT ON TABLE  member                 IS '회원';
COMMENT ON COLUMN member.member_no       IS '군번 (간부 12-12345, 병사 12-12345678)';
COMMENT ON COLUMN member.password        IS '비밀번호 (SHA-256 해시, 소문자 16진수 64자)';
COMMENT ON COLUMN member.grade           IS '등급 super/admin/user';
COMMENT ON COLUMN member.approve_account IS '가입 승인 여부 Y/N (기본값 N)';
COMMENT ON COLUMN member.account_lock    IS '계정 잠금 여부 Y/N (기본값 N)';
COMMENT ON COLUMN member.login_fail_cnt  IS '로그인 실패 횟수 (5회 이상 잠금, 기본값 0)';
COMMENT ON COLUMN member.name            IS '한글 이름';
COMMENT ON COLUMN member.unit_name       IS '한글 부대명';
COMMENT ON COLUMN member.rank            IS '계급 (이병, 일병 ... 중령, 대령)';
COMMENT ON COLUMN member.gender          IS '성별 M/F';
COMMENT ON COLUMN member.birth_dt        IS '생년월일 (나이 계산)';
COMMENT ON COLUMN member.reg_dt          IS '가입일시';
COMMENT ON COLUMN member.death_dt        IS '사망일자 (입력되면 로그인 불가)';

-- 기본 데이터
-- 테스트 회원 40명 (비밀번호는 순서대로 test01 ~ test40, SHA-256 해시)
-- 1. 김태준 / test01
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('05-10001', '678e82d907d3e6e71f81d5cf3ddacc3671dc618c38a1b7a9f9393a83d025b296', 'super', 'Y', 'N', 0, N'김태준', N'영웅대대', N'중령', 'M', DATE '1982-03-14');
-- 2. 박진우 / test02
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('10-20002', 'e1c10806027637577653a25120e4a8437be5207c2e250181823a4fc323eaee39', 'admin', 'Y', 'N', 0, N'박진우', N'영웅대대', N'소령', 'M', DATE '1987-11-05');
-- 3. 김범수 / test03
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('17-70341298', '583a28281f4bfdd44741598f4936203ae0bdce11af0dba28045de6347205f8bf', 'admin', 'Y', 'N', 0, N'김범수', N'영웅대대', N'병장', 'M', DATE '1996-03-03');
-- 4. 정현우 / test04
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('25-71000001', 'f720b3af7f840c8befb62fd1c8b6a2c6ff1dec71afd16ab4643efa06cf8c1708', 'user', 'Y', 'N', 0, N'정현우', N'영웅대대', N'병장', 'M', DATE '2004-05-30');
-- 5. 윤성민 / test05
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('26-71000003', 'e7fd31a6cedd36da17c97b877eb07751d377631eaa58918e2a4a803a45a97862', 'user', 'N', 'N', 0, N'윤성민', N'영웅대대', N'일병', 'M', DATE '2006-08-09');
-- 6. 서동현 / test06
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('06-10005', 'c20f38b5589a5587f737a654986e94d12d37257e840dbcb0e7fb939ca8e530e0', 'user', 'Y', 'N', 0, N'서동현', N'백호대대', N'중령', 'M', DATE '1983-09-17');
-- 7. 이서연 / test07
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('12-20001', 'f7b32379e406d7e9dcc576e187a35b7ea6be5029943ed605aea2e3db4fc445cd', 'admin', 'Y', 'N', 0, N'이서연', N'백호대대', N'대위', 'F', DATE '1990-07-22');
-- 8. 최민호 / test08
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('18-30001', '560ec4a825e1524b8bd593f08932340567abe70c6b4de864de844a0fb72fcefd', 'user', 'Y', 'N', 0, N'최민호', N'백호대대', N'중사', 'M', DATE '1997-02-18');
-- 9. 강지훈 / test09
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('25-71000002', '44ed4b7a244f8303f3e322c095b110bfb4a048d4eeb21d0a0ed4b6dba647b34f', 'user', 'Y', 'N', 0, N'강지훈', N'백호대대', N'상병', 'M', DATE '2005-01-12');
-- 10. 한승우 / test10
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('26-71000004', 'ec2738feb2bbb0bc783eb4667903391416372ba6ed8b8dddbebbdb37e5102473', 'user', 'Y', 'Y', 5, N'한승우', N'백호대대', N'이병', 'M', DATE '2006-12-01');
-- 11. 오세진 / test11
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('08-10011', '744ea9ec6fa0a83e9764b4e323d5be6b55a5accfc7fe4c08eab6a8de1fca4855', 'user', 'Y', 'N', 0, N'오세진', N'청룡대대', N'중령', 'M', DATE '1985-04-21');
-- 12. 임재윤 / test12
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('25-71000005', 'a98ec5c5044800c88e862f007b98d89815fc40ca155d6ce7909530d792e909ce', 'user', 'Y', 'N', 0, N'임재윤', N'청룡대대', N'병장', 'M', DATE '2004-11-08');
-- 13. 조민재 / test13
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('26-71000005', '166fb78f0f44d271a2d9065272a67ba373c3266b59d85847c02ef695af0cbf3f', 'user', 'Y', 'N', 0, N'조민재', N'청룡대대', N'일병', 'M', DATE '2006-03-19');
-- 14. 신지원 / test14
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('11-10012', '40cca5cc13abf91c7d5a72c0aea9bcbea4108946e67f24c0c23003cbf307efa2', 'user', 'Y', 'N', 0, N'신지원', N'백마대대', N'소령', 'F', DATE '1988-06-02');
-- 15. 배성호 / test15
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('25-71000006', 'ebb39b342baead7aa52c0bcd6c0d4ba061b42f3a9dd6bafa2407a096b91b2450', 'user', 'Y', 'N', 0, N'배성호', N'백마대대', N'상병', 'M', DATE '2005-07-25');
-- 16. 문태양 / test16
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('26-71000006', '8ffd063b93a29f84389a635552740a9f0a7234169994158fb19692f5964dd7f5', 'user', 'Y', 'N', 0, N'문태양', N'백마대대', N'이병', 'M', DATE '2007-01-30');
-- 17. 권혁준 / test17
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('16-10013', '813e41d4092656716cb0b46a1e5002857066cdaef8decf182ae15abf0b43b8d5', 'user', 'Y', 'N', 0, N'권혁준', N'설악대대', N'대위', 'M', DATE '1993-10-12');
-- 18. 남기훈 / test18
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('25-71000007', 'b3c0e5febe1ec8875cd4a06fa4a99abf270de3f131d83a65f897322edbc12aec', 'user', 'Y', 'N', 0, N'남기훈', N'설악대대', N'병장', 'M', DATE '2004-08-16');
-- 19. 송민규 / test19
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('26-71000007', '840b1bf550a873a1dbed1381abe379cb9f1e76067b6de54bcd37367ce6ca3c0a', 'user', 'Y', 'N', 0, N'송민규', N'설악대대', N'상병', 'M', DATE '2005-12-03');
-- 20. 유하은 / test20
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('24-10014', '946cc198869790373cd8424cd9073e9e29aaa17b6f6a6ec55b38110cae856385', 'user', 'Y', 'N', 0, N'유하은', N'비봉대대', N'중위', 'F', DATE '2001-02-27');
-- 21. 장우진 / test21
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('25-71000008', 'aefd57c8c2afdaad0a5352b0ce87131a85a08f5c87a87f166f0ce1e213f4c0fd', 'user', 'Y', 'N', 0, N'장우진', N'비봉대대', N'상병', 'M', DATE '2005-04-09');
-- 22. 홍석현 / test22
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('26-71000008', '759cfde265aaddb6f728ed08d97862bbd9b56fd39de97a049c640b4c5b70aac9', 'user', 'Y', 'N', 0, N'홍석현', N'비봉대대', N'일병', 'M', DATE '2006-10-22');
-- 23. 안재성 / test23
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('07-10015', '4e758d4760a6cffc347cdb45f0966d20f481bad806731c4c0e44f21cf9d90bb5', 'user', 'Y', 'N', 0, N'안재성', N'천마대대', N'중령', 'M', DATE '1984-12-05');
-- 24. 고은찬 / test24
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('25-71000009', '65b440e2e0a921e4a9adc14445374d498a95d05f299d791548d6838eb0ae65df', 'user', 'Y', 'N', 0, N'고은찬', N'천마대대', N'병장', 'M', DATE '2004-02-14');
-- 25. 양준서 / test25
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('26-71000009', '0342840f6340d15691f4be1c0e0157fb0983992c4f436c18267d41dbe6bb74a2', 'user', 'Y', 'N', 0, N'양준서', N'천마대대', N'이병', 'M', DATE '2007-05-11');
-- 26. 황도현 / test26
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('12-10016', 'ebe9f9116525a660751600a7f897df4b03d45b5dfc17ae36a9dd33b34f9849b4', 'user', 'Y', 'N', 0, N'황도현', N'맹호대대', N'소령', 'M', DATE '1989-08-30');
-- 27. 전승민 / test27
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('25-71000010', 'a45c66cfc88915d1fc91bf998ea726b34c530b63b38984f5a0f313766b799808', 'user', 'Y', 'N', 0, N'전승민', N'맹호대대', N'상병', 'M', DATE '2005-09-18');
-- 28. 노건우 / test28
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('26-71000010', '94384f0790043d99b7b85cb0f518eccdbfdf066b72324e3d996c4d0c738b65b5', 'user', 'Y', 'N', 0, N'노건우', N'맹호대대', N'일병', 'M', DATE '2006-04-26');
-- 29. 류나연 / test29
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('19-10017', '15dfe842cd5eb4a591465c8e8927e16cd2b16e3ca7b4312933d763882f38270f', 'user', 'Y', 'N', 0, N'류나연', N'충무대대', N'대위', 'F', DATE '1996-05-15');
-- 30. 심재혁 / test30
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('25-71000011', '98b96436416b60ef629ebe764dc75bb2d3052145829b24aa43a5168aabf0942d', 'user', 'Y', 'N', 0, N'심재혁', N'충무대대', N'병장', 'M', DATE '2004-07-07');
-- 31. 하준영 / test31
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('26-71000011', '5261b37d94728f221fd8d25e9f9eff5584316d8a990372fe9282aa7e6d6710e9', 'user', 'Y', 'N', 0, N'하준영', N'충무대대', N'상병', 'M', DATE '2005-11-21');
-- 32. 구본석 / test32
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('26-10018', '91d3510c0672508f97b00f917e513e4dc2f57dd6e53cab95c28eebdc3f88a108', 'user', 'Y', 'N', 0, N'구본석', N'을지대대', N'소위', 'M', DATE '2003-01-09');
-- 33. 곽민석 / test33
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('25-71000012', '76226c5fd1ad06a945da03fc6ff776e7681c33661925f3d397ac8e18b4eaf564', 'user', 'Y', 'N', 0, N'곽민석', N'을지대대', N'상병', 'M', DATE '2005-03-28');
-- 34. 차은호 / test34
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('26-71000012', 'bd7c74fc6804bfd3bab881c04f81236c862b06606a8228dfc29174d05eb9e6fb', 'user', 'Y', 'N', 0, N'차은호', N'을지대대', N'이병', 'M', DATE '2006-09-13');
-- 35. 백승훈 / test35
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('17-10019', '43e3603bfec2885d2184d8534a9a68c65261792f5fbb6b39aab287b4b86eeaf0', 'user', 'Y', 'N', 0, N'백승훈', N'화랑대대', N'대위', 'M', DATE '1994-11-24');
-- 36. 성지호 / test36
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('25-71000013', '66643f8964abd994a78b8644ecdf19ddbb7fce48bcdd08dd91d3b0aa2d8476fc', 'user', 'Y', 'N', 0, N'성지호', N'화랑대대', N'병장', 'M', DATE '2004-12-19');
-- 37. 우태경 / test37
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('26-71000013', 'cefaef766de65a7384333fb99cc21c0e65e04e53df10d4439d70eb70b505a02d', 'user', 'Y', 'N', 0, N'우태경', N'화랑대대', N'일병', 'M', DATE '2006-06-05');
-- 38. 천유진 / test38
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('25-10020', 'e2ed63496eb5fd475c93110f8d05d3e079b69e59bd84f30b5e1b8cb8d3d22ca5', 'user', 'Y', 'N', 0, N'천유진', N'계백대대', N'중위', 'F', DATE '2002-03-16');
-- 39. 변상혁 / test39
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('25-71000014', '62844dae9249e8443c13aee33f15743fa254498031e3949727358ce7c8168d97', 'user', 'Y', 'N', 0, N'변상혁', N'계백대대', N'상병', 'M', DATE '2005-08-01');
-- 40. 진현서 / test40
INSERT INTO member (member_no, password, grade, approve_account, account_lock, login_fail_cnt, name, unit_name, rank, gender, birth_dt)
VALUES ('26-71000014', 'f3dc2b17fd23faab2deb6216ac9033e3c2670327abc6166794c16ce9437bc4b4', 'user', 'Y', 'N', 0, N'진현서', N'계백대대', N'이병', 'M', DATE '2007-02-23');

COMMIT;
