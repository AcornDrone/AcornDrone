
# ============================================================
# 2. 고전 기법(물리 공식) 복원 + 신뢰도 지도
# ============================================================

def _guided(I, p, r, eps):
    """가이드 필터: 경계는 살리고 값만 부드럽게 (I 는 기준 이미지, p 는 다듬을 값)"""
    box = lambda a: cv2.boxFilter(a, -1, (r, r))
    mI, mp = box(I), box(p)
    a = (box(I * p) - mI * mp) / (box(I * I) - mI * mI + eps)
    b = mp - a * mI
    return box(a) * I + box(b)


def _smooth(x, lo, hi):
    """lo 이하 0, hi 이상 1, 사이는 부드럽게 (신뢰도 계산용)"""
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return (t * t * (3 - 2 * t)).astype(np.float32)


def _dehaze(img, omega=0.85, t0=0.25):
    """Dark Channel Prior 안개 제거. 대기 산란 모델 I = J*t + A*(1-t) 에서 J 를 역산. (J, t) 반환"""
    I = img.astype(np.float32) / 255
    patch = max(7, int(max(img.shape[:2]) / 40) | 1)
    kernel = np.ones((patch, patch), np.uint8)
    dark = cv2.erode(I.min(axis=2), kernel)
    n = max(1, int(dark.size * 0.001))                               # 가장 뿌연 상위 0.1% 픽셀 = 대기광 A
    A = I.reshape(-1, 3)[np.argsort(dark.ravel())[-n:]].mean(axis=0)
    t = 1 - omega * cv2.erode((I / np.maximum(A, 1e-3)).min(axis=2), kernel)
    gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
    t = np.clip(_guided(gray, t.astype(np.float32), max(15, patch * 4), 1e-3), 0, 1)
    J = (I - A) / np.maximum(t, t0)[..., None] + A
    return np.clip(J * 255, 0, 255).astype(np.uint8), t


def _gray_world(img, strength=0.8):
    """색 치우침 보정 (황사의 노란 빛 제거)"""
    x = img.astype(np.float32)
    m = x.reshape(-1, 3).mean(0)
    gain = 1 + (m.mean() / np.maximum(m, 1e-3) - 1) * strength
    return np.clip(x * gain, 0, 255).astype(np.uint8)


def _low_light(img, gamma=0.6):
    """야간 밝기 보정 (Retinex 방식). 조명 L 을 추정해 나눠 줌. (J, L) 반환"""
    I = img.astype(np.float32) / 255
    L = I.max(axis=2)
    L = np.clip(_guided(L, L, max(15, int(max(img.shape[:2]) / 30)), 1e-2), 1e-3, 1)
    J = np.clip(I / np.maximum(L ** gamma, 0.08)[..., None] * 255, 0, 255).astype(np.uint8)
    return cv2.bilateralFilter(J, 5, 25, 5), L


def prior_restore(img, weather):
    """
    고전 기법 복원. img: RGB uint8
    반환: P (RGB uint8, 1차 복원), C (float32 0~1, 신뢰도: 1 = 실제 정보가 충분, 0 = 정보 거의 없음)
    """
    if weather == "fog":
        P, t = _dehaze(img, omega=0.85, t0=0.25)
        C = _smooth(t, 0.20, 0.45)
    elif weather == "dust":
        P, t = _dehaze(_gray_world(img, 0.85), omega=0.8, t0=0.25)
        P = _gray_world(P, 0.5)
        C = _smooth(t, 0.20, 0.45)
    elif weather == "dark":
        P, L = _low_light(img)
        C = _smooth(L, 0.015, 0.08)
    elif weather == "rain":
        J, t = _dehaze(img, omega=0.6, t0=0.4)                          # 빗발 장막 약하게 제거
        base = cv2.bilateralFilter(J, 9, 40, 9).astype(np.float32)
        detail = J.astype(np.float32) - base
        detail = np.where(detail > 0, detail * 0.35, detail)            # 밝은 빗줄기(양의 디테일) 억제
        P = np.clip(base + detail, 0, 255).astype(np.uint8)
        C = _smooth(t, 0.20, 0.45)
    else:
        raise ValueError(weather)
    return P, C


# ---------- 고전 기법 결과 캐시 (학습 때 매번 계산하면 느리므로 처음 한 번만 계산) ----------

def cache_paths(inp_path, split, weather, identity):
    """identity=True 이면 '깨끗한 원본에 고전 기법을 적용한 결과' (맑은 곳을 건드리지 않게 학습할 때 사용)"""
    stem = inp_path.stem + ("_id" if identity else "")
    source = inp_path.parts[-5]                       # weather(합성) 또는 gan(생성): 이름이 같아도 섞이지 않게
    folder = PRIOR_CACHE / source / split / weather
    return folder / f"{stem}_P.jpg", folder / f"{stem}_C.png"


def build_one_cache(item):
    inp, tgt, w, split = item
    for identity, src in ((False, inp), (True, tgt)):
        p_path, c_path = cache_paths(inp, split, w, identity)
        if p_path.exists() and c_path.exists():
            continue
        img = limit_side(read_image(src), CACHE_SIDE)
        P, C = prior_restore(img, w)
        p_path.parent.mkdir(parents=True, exist_ok=True)
        ok, buf = cv2.imencode(".jpg", cv2.cvtColor(P, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 95])
        buf.tofile(str(p_path))
        save_image((C * 255).astype(np.uint8), c_path)


def build_cache(pairs, split):
    todo = [(inp, tgt, w, split) for inp, tgt, w in pairs
            if not all(p.exists() for idn in (False, True) for p in cache_paths(inp, split, w, idn))]
    if not todo:
        return
    print(f"고전 기법 결과 계산 중 ({split}, {len(todo)}쌍, 처음 한 번만): {PRIOR_CACHE / split}")
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as ex:
        for i, _ in enumerate(ex.map(build_one_cache, todo), 1):
            if i % 100 == 0 or i == len(todo):
                print(f"  {i}/{len(todo)}  ({time.time() - t0:.0f}s)")

