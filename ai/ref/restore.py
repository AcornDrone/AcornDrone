"""
Team Dfence 악천후 이미지 복원 (단일 파일)

전체 흐름 (v4, 기본 --model deep)
  입력 사진 + 환경(dark/dust/fog/rain)
    1) 되살리기 : 딥러닝(DeepRestore)이 입력 사진만 보고 복원 이미지 R 출력
    2) 신뢰도   : 같은 딥러닝이 픽셀마다 "실제 정보가 남아 있는 정도" C (0~1)도 출력
                  학습 때만 고전 기법(물리 공식)을 선생님으로 사용
                  fog, dust, rain : 투과율 t 가 낮을수록(짙을수록) C 낮음
                  dark            : 밝기 L 이 낮을수록(빛이 없을수록) C 낮음
    3) 만들어내기: C 가 낮은 곳만 이미지 채우기(inpainting)로 채움 -> 표시용 이미지 D
    4) 탐지      : YOLO 는 R (images 폴더) 로만 탐지한다. D 는 사람이 보는 화면용
    5) 화면      : D 에서 생성된 영역은 빗금 + 테두리로 표시 (display 폴더)

모델 5종 (--model)
  deep   : [v4 기본] 순수 딥러닝. 복원할 때 공식 계산 없음 (학습 때만 고전 기법을 선생님으로 사용)
  hybrid : [v3] 고전 기법 결과 P 에 딥러닝 보정(최대 ±0.3)을 더함. 학습 시작점 = 고전 기법 그대로
  prior  : 고전 기법만 사용 (학습 없음, 비교 기준)
  phys   : v1, v2 물리 기반 딥러닝 (이전 버전)
  unet   : 기본 U-Net (이전 버전)

폴더 구조 (이 파일은 defence_project_1 바로 아래에 둔다):
defence_project_1/
  restore.py                      <- 이 파일
  data_set/                       <- synth_weather.py 결과 (pairs.csv, weather/...)
  runs/[모델]_[버전]/             <- 가중치(best.pt), 학습 기록, 확인용 이미지
  runs/prior_cache_p1/            <- 고전 기법 결과 저장(처음 한 번 계산, 이후 재사용). 지워도 다시 만들어짐
  restored/[모델]_[버전]/
    [환경]/[split]/images, labels <- 복원 이미지 R (YOLO 탐지용) + 라벨
    [환경]/[split]/display        <- 표시용 D (생성 영역 빗금 표시)
    [환경]/[split]/conf           <- 신뢰도 지도 (빨강 = 믿기 어려운 곳)
    [환경]/data.yaml              <- YOLO 평가용
    compare/                      <- 입력 | 복원 R | 표시용 D | 원본
    metrics_[split].csv, gen_[split].csv
    infer/[환경]/                 <- 실제 사진 결과 (R, display, conf, compare)

설치: pip install torch opencv-python numpy

실행:
  python restore.py train                                     (v4 순수 딥러닝 학습: runs/deep_v4)
  python restore.py test                                      (test 평가 + 복원/생성 이미지 저장)
  python restore.py infer --input runs/real_images/fog --weather fog
  python restore.py train --data both --tag v5                 (합성 + CycleGAN 생성 데이터로 학습: runs/deep_v5)
  python restore.py test --model prior                        (고전 기법만으로 평가: 학습 없음)
  python restore.py train --model hybrid --tag v3             (v3 학습)
  python restore.py test --model hybrid --tag v3              (test 평가 + 복원/생성 이미지 저장)
  python restore.py infer --model hybrid --tag v3 --input runs/real_images/fog --weather fog
  --gen-thr 0.5 : 신뢰도가 이 값보다 낮은 곳을 생성 영역으로 봄 / --no-gen : 생성 단계 끔
"""
import argparse
import csv
import os
import random
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset

from models import *
# BASE = Path(__file__).resolve().parent
# DATASET = BASE / "data_set"
# WEATHER_DIR = DATASET / "weather"
# WEATHERS = ["dark", "dust", "fog", "rain"]
# W2I = {w: i for i, w in enumerate(WEATHERS)}
# IMG_EXTS = [".jpg", ".jpeg", ".png"]

RESTORED = BASE / "restored"   # 복원 이미지 저장 위치 (data_set 과 같은 높이)
PRIOR_VERSION = "p1"           # 고전 기법을 바꾸면 이 값을 바꿔서 캐시를 새로 만든다
PRIOR_CACHE = BASE / "runs" / f"prior_cache_{PRIOR_VERSION}"
CACHE_SIDE = 1024              # 캐시와 학습에 쓰는 최대 변 길이 (test/infer 의 --max-side 기본값과 같음)


def run_name(args):
    return f"{args.model}_{args.tag}"            # 예) hybrid_v3


def runs_dir(args):
    return BASE / "runs" / run_name(args)        # 가중치와 학습 기록


def restored_dir(args):
    return RESTORED / run_name(args)             # 복원 이미지


def uses_prior(model_name):
    """학습·평가 때 고전 기법 결과(캐시)가 필요한 모델"""
    return model_name in ("hybrid", "prior", "deep")


def prior_at_inference(model_name):
    """복원할 때도 고전 기법을 계산해서 입력으로 넣는 모델 (deep 은 학습 때만 씀)"""
    return model_name in ("hybrid", "prior")


def read_class_names():
    yml = DATASET / "KIIT-MiTA" / "KIIT-MiTA.yml"
    names, in_names = [], False
    if yml.exists():
        for line in yml.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("names:"):
                in_names = True
                continue
            if in_names and line.strip().startswith("- "):
                names.append(line.strip()[2:].strip())
            elif in_names and line.strip():
                break
    return names


# ============================================================
# 1. 이미지 입출력
# ============================================================


def save_image(img, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if img.ndim == 3:
        img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
    ok, buf = cv2.imencode(path.suffix, img)
    if ok:
        buf.tofile(str(path))


# ============================================================
# 3. 데이터: (합성 이미지, 원본 이미지, 환경) 쌍
# ============================================================

# 학습 데이터 종류 (--data)
#   synth : synth_weather.py 가 공식으로 만든 합성 (data_set/weather, pairs.csv)
#   gan   : weather_gan.py 가 CycleGAN 으로 만든 생성 (data_set/gan, pairs_gan.csv)
#   both  : 둘 다
DATA_SOURCES = {"synth": (DATASET / "pairs.csv", WEATHER_DIR, "python synth_weather.py"),
                "gan": (DATASET / "pairs_gan.csv", DATASET / "gan", "python weather_gan.py generate --weather [환경]")}


# ============================================================
# 4. 모델
# ============================================================


def load_model(args, device):
    if args.model == "prior":
        print("모델: 고전 기법만 사용 (학습 없음)")
        return PriorOnly()
    ckpt_path = runs_dir(args) / "best.pt"
    if not ckpt_path.exists():
        print(f"[오류] 학습된 가중치가 없습니다: {ckpt_path}  먼저 python restore.py train --model {args.model} --tag {args.tag} 을 실행하세요.")
        return None
    ckpt = torch.load(ckpt_path, map_location=device)
    model = build_model(ckpt.get("model_name", args.model), ckpt["base"]).to(device)
    model.load_state_dict(ckpt["model"])
    model.eval()
    print(f"가중치: {ckpt_path} (에폭 {ckpt['epoch']}, 검증 PSNR {ckpt['psnr']:.2f})")
    return model


# ============================================================
# 6. 학습
# ============================================================

def train(args):
    if args.model == "prior":
        print("[안내] prior 는 학습이 필요 없습니다. python restore.py test --model prior 로 바로 평가하세요.")
        return
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.set_num_threads(os.cpu_count() or 4)
    random.seed(args.seed); np.random.seed(args.seed); torch.manual_seed(args.seed)

    train_pairs = find_pairs("train", args.limit, args.data)
    valid_pairs = find_pairs("val", args.limit, args.data)
    valid_split = "val"
    if args.limit:  # 외우기 테스트: 학습한 이미지로 그대로 평가
        valid_pairs, valid_split = train_pairs, "train"
    if args.repeat == 0:
        args.repeat = 40 if args.limit else 1
    if not train_pairs:
        print(f"[오류] 학습 데이터가 없습니다. {WEATHER_DIR} 안에 dark, dust, fog, rain 폴더가 있는지 확인하세요.")
        return
    use_prior = uses_prior(args.model)
    if use_prior:
        build_cache(train_pairs, "train")
        build_cache(valid_pairs, valid_split)

    out_dir = runs_dir(args)
    print(f"실행 이름: {run_name(args)} / 장치: {device} / 학습 {len(train_pairs)}쌍 x 패치 {args.repeat}개 / 검증 {len(valid_pairs)}쌍")

    train_ds = PairDataset(train_pairs, "train", train=True, crop=args.crop, repeat=args.repeat,
                           identity=args.identity, use_prior=use_prior)
    valid_ds = PairDataset(valid_pairs, valid_split, train=False, eval_size=args.eval_size, use_prior=use_prior)
    train_dl = DataLoader(train_ds, batch_size=args.batch, shuffle=True, num_workers=0)
    valid_dl = DataLoader(valid_ds, batch_size=args.batch, shuffle=False, num_workers=0)

    model = build_model(args.model, args.base).to(device)
    print(f"모델 파라미터 수: {sum(p.numel() for p in model.parameters()):,}")
    optim = torch.optim.Adam(model.parameters(), lr=args.lr)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(optim, T_max=args.epochs, eta_min=args.lr * 0.05)

    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = out_dir / "train_log.csv"
    with open(log_path, "w", encoding="utf-8") as f:
        f.write("epoch,train_loss," + ",".join(KEYS) + ","
                + ",".join(f"psnr_{w}" for w in WEATHERS) + ",lr,seconds\n")

    best, result = -1.0, None
    if prior_at_inference(args.model):
        result = evaluate(model, valid_dl, device)
        print_eval("학습 전 = 고전 기법만", result)

    for epoch in range(1, args.epochs + 1):
        model.train()
        t0, total, count = time.time(), 0.0, 0
        for x, y, wid in train_dl:
            x, y, wid = x.to(device), y.to(device), wid.to(device)
            if args.model == "deep":   # 원본 + 고전 기법(선생님) + 신뢰도
                R, C = model(x, wid, return_conf=True)
                loss = (F.l1_loss(R, y) + args.prior_weight * F.l1_loss(R, x[:, 3:6])
                        + args.conf_weight * F.l1_loss(C, x[:, 6:7]))
            else:
                loss = F.l1_loss(model(x, wid), y)
            optim.zero_grad()
            loss.backward()
            optim.step()
            total += loss.item() * x.size(0)
            count += x.size(0)
        sched.step()
        train_loss = total / count

        if epoch % args.eval_every == 0 or epoch == args.epochs:
            result = evaluate(model, valid_dl, device)
            a = result["all"]
            sec = time.time() - t0
            per_w = " ".join(f"{w}:{result[w]['psnr_after']:.1f}" for w in WEATHERS if w in result)
            print(f"[{epoch:3d}/{args.epochs}] loss {train_loss:.4f} | "
                  f"PSNR {a['psnr_before']:.2f}→{a['psnr_after']:.2f} | "
                  f"SSIM {a['ssim_before']:.3f}→{a['ssim_after']:.3f} | {per_w} | {sec:.0f}s")
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(f"{epoch},{train_loss:.5f}," + ",".join(f"{a[k]:.4f}" for k in KEYS) + ","
                        + ",".join(f"{result[w]['psnr_after']:.3f}" if w in result else "" for w in WEATHERS)
                        + f",{sched.get_last_lr()[0]:.6f},{sec:.1f}\n")
            if a["psnr_after"] > best:
                best = a["psnr_after"]
                torch.save({"model": model.state_dict(), "model_name": args.model, "base": args.base,
                            "epoch": epoch, "psnr": best}, out_dir / "best.pt")
                save_samples(model, valid_ds, device, out_dir / "samples_best.jpg")
        else:
            print(f"[{epoch:3d}/{args.epochs}] loss {train_loss:.4f}")

    print_eval("검증 마지막 에폭", result)
    print(f"최고 검증 PSNR: {best:.2f} / 가중치: {out_dir / 'best.pt'}")
    print(f"확인용 이미지 (입력 | 고전 기법 | 복원 | 정답): {out_dir / 'samples_best.jpg'}")


# ============================================================
# 7. 복원(R) + 신뢰도(C) + 생성(D)
# ============================================================

def restore_full(model, img, weather, device, max_side, use_prior):
    """
    원래 크기 이미지 복원. 최대 변을 max_side로 줄여 복원한 뒤 원래 크기로 되돌림
    반환: R (RGB uint8), C (float32 0~1, use_prior 가 아니면 None)
    """
    h, w = img.shape[:2]
    s = min(1.0, max_side / max(h, w))
    k = model.multiple
    nh, nw = max(k, int(round(h * s / k)) * k), max(k, int(round(w * s / k)) * k)
    small = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)
    x = to_tensor(small)
    C = None
    if use_prior:
        P, C = prior_restore(small, weather)
        x = torch.cat([x, to_tensor(P), torch.from_numpy(C)[None]], dim=0)
    wid = torch.tensor([W2I[weather]], device=device)
    with torch.no_grad():
        if getattr(model, "predicts_conf", False):        # deep: 신뢰도도 딥러닝이 예측
            p, c = model(x.unsqueeze(0).to(device), wid, return_conf=True)
            p, C = p[0], c[0, 0].cpu().numpy().astype(np.float32)
        else:
            p = model(x.unsqueeze(0).to(device), wid)[0]
    p = (p.permute(1, 2, 0).cpu().numpy() * 255).clip(0, 255).astype(np.uint8)
    R = cv2.resize(p, (w, h), interpolation=cv2.INTER_CUBIC)
    if C is not None:
        C = cv2.resize(C, (w, h), interpolation=cv2.INTER_LINEAR)
    return R, C


SKY_TEXTURE = 0.004   # 이 값보다 무늬가 약하고 사진 위쪽 끝에 붙은 영역은 하늘로 보고 생성하지 않음


def generate_fill(R, C, src, thr=0.5, min_area=0.002):
    """
    신뢰도 C 가 thr 보다 낮은 곳을 '복원 불가 영역'으로 보고 이미지 채우기(inpainting)로 채움
    src: 원래 입력 (하늘 판별에 사용)
    반환: D (채운 이미지), display (D + 생성 영역 빗금·테두리), mask (생성 영역 0/1), 생성 비율
    """
    h, w = R.shape[:2]
    mask = (C < thr).astype(np.uint8)
    k = max(3, int(max(h, w) / 100) | 1)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))   # 작은 점 제거
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))  # 작은 구멍 메움
    # 하늘 판별용 무늬 세기: 하늘은 원래 무늬가 없어서 "정보 없음"으로 잡히지만 채울 대상이 아님
    gray = cv2.cvtColor(src, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
    texture = cv2.blur(np.abs(cv2.Laplacian(cv2.GaussianBlur(gray, (3, 3), 0), cv2.CV_32F)), (15, 15))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask)
    for i in range(1, n):
        region = lab == i
        if stats[i, cv2.CC_STAT_AREA] < min_area * h * w:                     # 너무 작은 영역 제외
            mask[region] = 0
        elif stats[i, cv2.CC_STAT_TOP] == 0 and texture[region].mean() < SKY_TEXTURE:
            mask[region] = 0                                                  # 위쪽 끝에 붙은 무늬 없는 영역 = 하늘
    ratio = float(mask.mean())
    if ratio == 0:
        return R.copy(), R.copy(), mask, 0.0

    # 채우기는 계산량이 커서 최대 변 512로 줄여서 함
    s = min(1.0, 512 / max(h, w))
    sw, sh = max(1, round(w * s)), max(1, round(h * s))
    small = cv2.resize(R, (sw, sh), interpolation=cv2.INTER_AREA)
    small_mask = (cv2.resize(mask, (sw, sh), interpolation=cv2.INTER_NEAREST) > 0).astype(np.uint8)
    filled = cv2.inpaint(small, small_mask, 5, cv2.INPAINT_TELEA)
    filled = cv2.resize(filled, (w, h), interpolation=cv2.INTER_CUBIC)

    # 경계가 티 나지 않게 부드럽게 섞음 (생성 영역 안쪽일수록 채운 이미지 비중 큼)
    blur = max(3, int(max(h, w) / 60) | 1)
    alpha = cv2.GaussianBlur(mask.astype(np.float32), (blur, blur), 0)[..., None]
    D = (R.astype(np.float32) * (1 - alpha) + filled.astype(np.float32) * alpha).astype(np.uint8)

    # 화면 표시용: 생성 영역에 노란 빗금 + 테두리
    display = D.copy()
    step = max(10, int(max(h, w) / 60))
    yy, xx = np.mgrid[0:h, 0:w]
    hatch = ((xx + yy) % step < max(2, step // 6)) & (mask > 0)
    display[hatch] = (0.5 * display[hatch] + 0.5 * np.array([255, 220, 0])).astype(np.uint8)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(display, contours, -1, (255, 220, 0), max(2, int(max(h, w) / 400)))
    cv2.putText(display, f"GEN {ratio * 100:.0f}%", (8, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 220, 0), 2)
    return D, display, mask, ratio


def conf_heatmap(C):
    """신뢰도 지도 그림: 빨강 = 믿기 어려운 곳(정보 부족), 파랑 = 믿을 만한 곳"""
    heat = cv2.applyColorMap(((1 - C) * 255).astype(np.uint8), cv2.COLORMAP_JET)
    return cv2.cvtColor(heat, cv2.COLOR_BGR2RGB)


def process_one(model, img, weather, device, args, use_prior):
    """복원 R, 신뢰도 C, 생성 D 를 한 번에. 반환: dict"""
    R, C = restore_full(model, img, weather, device, args.max_side, use_prior)
    out = {"R": R, "C": C, "display": None, "ratio": 0.0}
    if C is not None and not args.no_gen:
        _, out["display"], _, out["ratio"] = generate_fill(R, C, img, args.gen_thr)
    return out


def test(args):
    """split(기본 test) 평가 + 복원 이미지 저장"""
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = load_model(args, device)
    if model is None:
        return
    model = model.to(device)
    use_prior = uses_prior(args.model)
    infer_prior = prior_at_inference(args.model)

    split = args.split
    if args.data == "both":
        print("[안내] test 는 --data synth 또는 --data gan 중 하나로 평가하세요 (파일 이름이 겹침).")
        return
    pairs = find_pairs(split, args.limit, args.data)
    if not pairs:
        print(f"[오류] {split} 데이터가 없습니다.")
        return
    if use_prior:
        build_cache(pairs, split)
    result = evaluate(model, DataLoader(PairDataset(pairs, split, train=False, eval_size=args.eval_size,
                                                    use_prior=use_prior), batch_size=args.batch), device)
    print_eval(split, result)

    out_root = restored_dir(args)
    out_root.mkdir(parents=True, exist_ok=True)
    compare, gen_rows = {}, []
    for i, (inp, tgt, w) in enumerate(pairs, 1):
        src = read_image(inp)
        o = process_one(model, src, w, device, args, infer_prior)
        folder = out_root / w / split
        save_image(o["R"], folder / "images" / inp.name)                # YOLO 탐지용 (이름은 입력과 같음)
        label = WEATHER_DIR / w / split / "labels" / f"{inp.stem}.txt"
        dst = folder / "labels" / label.name
        dst.parent.mkdir(parents=True, exist_ok=True)
        if label.exists():
            shutil.copy2(label, dst)
        else:
            dst.write_text("", encoding="utf-8")
        if o["C"] is not None:
            save_image(conf_heatmap(o["C"]), folder / "conf" / f"{inp.stem}.jpg")
            gen_rows.append((w, inp.name, o["ratio"], float(o["C"].mean())))
        if o["display"] is not None:
            save_image(o["display"], folder / "display" / f"{inp.stem}.jpg")
        if len(compare.setdefault(w, [])) < 3:                          # 환경별 비교 이미지 3장
            ims = [src, o["R"]] + ([o["display"]] if o["display"] is not None else []) + [read_image(tgt)]
            compare[w].append(np.hstack([cv2.resize(m, (256, 256)) for m in ims]))
        if i % 50 == 0 or i == len(pairs):
            print(f"  복원 이미지 저장 {i}/{len(pairs)}")

    names = read_class_names()
    for w in WEATHERS:
        folder = out_root / w
        if not folder.exists():
            continue
        lines = [f"path: {folder.as_posix()}", f"train: {split}/images", f"val: {split}/images", f"test: {split}/images",
                 f"nc: {len(names)}", "names:"] + [f"  {k}: {n}" for k, n in enumerate(names)]
        (folder / "data.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")
        if compare.get(w):
            save_image(np.vstack(compare[w]), out_root / "compare" / f"{w}_{split}.jpg")

    with open(out_root / f"metrics_{split}.csv", "w", encoding="utf-8") as f:
        f.write("weather,n," + ",".join(KEYS) + "\n")
        for w in WEATHERS + ["all"]:
            if w in result:
                r = result[w]
                f.write(f"{w},{r['n']}," + ",".join(f"{r[k]:.4f}" for k in KEYS) + "\n")
    if gen_rows:
        with open(out_root / f"gen_{split}.csv", "w", encoding="utf-8") as f:
            f.write("weather,image,gen_ratio,conf_mean\n")
            for row in gen_rows:
                f.write(f"{row[0]},{row[1]},{row[2]:.4f},{row[3]:.4f}\n")
    print(f"복원 이미지 R (YOLO 탐지용, 라벨·data.yaml 포함): {out_root / '[환경]' / split / 'images'}")
    print(f"표시용 D (생성 영역 빗금): {out_root / '[환경]' / split / 'display'}")
    print(f"비교 이미지 (입력 | 복원 R | 표시용 D | 원본): {out_root / 'compare'}")
    print(f"점수 기록: {out_root / f'metrics_{split}.csv'}")


def infer(args):
    """정답 없는 실제 사진 복원. restored/[모델]_[버전]/infer/[환경] 에 저장"""
    if not args.input or not args.weather:
        print("[오류] --input [사진 폴더 또는 파일] 과 --weather [dark/dust/fog/rain] 을 지정하세요.")
        return
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = load_model(args, device)
    if model is None:
        return
    model = model.to(device)
    use_prior = prior_at_inference(args.model)

    src = Path(args.input)
    if not src.is_absolute() and not src.exists():
        src = BASE / src
    files = [src] if src.is_file() else sorted(p for p in src.iterdir() if p.suffix.lower() in IMG_EXTS)
    out_root = restored_dir(args) / "infer" / args.weather
    for path in files:
        img = read_image(path)
        o = process_one(model, img, args.weather, device, args, use_prior)
        save_image(o["R"], out_root / path.name)
        if o["C"] is not None:
            save_image(conf_heatmap(o["C"]), out_root / "conf" / f"{path.stem}.jpg")
        if o["display"] is not None:
            save_image(o["display"], out_root / "display" / f"{path.stem}.jpg")
        h = 360
        ims = [img, o["R"]] + ([o["display"]] if o["display"] is not None else [])
        row = [cv2.resize(m, (int(img.shape[1] * h / img.shape[0]), h)) for m in ims]
        save_image(np.hstack(row), out_root / "compare" / f"{path.stem}_compare.jpg")
        print(f"  {path.name} 완료 (생성 영역 {o['ratio'] * 100:.0f}%)")
    print(f"복원 이미지 R: {out_root}")
    print(f"비교 이미지 (입력 | 복원 R | 표시용 D): {out_root / 'compare'}")


# ============================================================

if __name__ == "__main__":
    main()
