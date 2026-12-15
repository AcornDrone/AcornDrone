import torch
from random import random


#!!

KEYS = ["psnr_before", "psnr_prior", "psnr_after", "ssim_before", "ssim_after"]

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


def evaluate(model, loader, device):
    """환경별 평균. before = 복원 전 입력, prior = 고전 기법만, after = 모델 복원 결과"""
    model.eval()
    stats = {}
    with torch.no_grad():
        for x, y, wid in loader:
            x, y, wid = x.to(device), y.to(device), wid.to(device)
            p = model(x, wid)
            raw = x[:, :3]
            pp = psnr(x[:, 3:6], y) if x.shape[1] == 7 else [float("nan")] * len(y)
            for wi, *vals in zip(wid.tolist(), psnr(raw, y), pp, psnr(p, y), ssim(raw, y), ssim(p, y)):
                s = stats.setdefault(WEATHERS[wi], [0] + [0.0] * len(KEYS))
                s[0] += 1
                for i, v in enumerate(vals, 1):
                    s[i] += v
    result = {w: dict(n=s[0], **{k: s[i + 1] / s[0] for i, k in enumerate(KEYS)}) for w, s in stats.items()}
    total = sum(r["n"] for r in result.values())
    result["all"] = {k: sum(r[k] * r["n"] for r in result.values()) / max(total, 1) for k in KEYS}
    result["all"]["n"] = total
    return result


def print_eval(title, result):
    print(f"  [{title}] 환경    장수   PSNR 입력 / 고전기법 / 결과      SSIM 입력→결과")
    for w in WEATHERS + ["all"]:
        if w in result:
            r = result[w]
            prior = "  -  " if np.isnan(r["psnr_prior"]) else f"{r['psnr_prior']:5.2f}"
            print(f"           {w:5s} {r['n']:5d}   {r['psnr_before']:5.2f} / {prior} / {r['psnr_after']:5.2f}"
                  f"      {r['ssim_before']:.3f} → {r['ssim_after']:.3f}")


def save_samples(model, dataset, device, path, per_weather=1):
    """환경별로 입력 | (고전 기법) | 복원 | 정답 을 가로로 붙인 확인용 이미지"""
    model.eval()
    rows, used = [], {}
    with torch.no_grad():
        for i in range(len(dataset)):
            x, y, wi = dataset[i]
            if used.get(wi, 0) >= per_weather:
                continue
            used[wi] = used.get(wi, 0) + 1
            p = model(x.unsqueeze(0).to(device), torch.tensor([wi], device=device))[0].cpu()
            parts = [x[:3]] + ([x[3:6]] if x.shape[0] == 7 else []) + [p, y]
            row = (torch.cat(parts, dim=2).permute(1, 2, 0).numpy() * 255).astype(np.uint8)
            row = np.ascontiguousarray(row)
            cv2.putText(row, WEATHERS[wi], (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
            rows.append(row)
    if rows:
        save_image(np.vstack(rows), path)