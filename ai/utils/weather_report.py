"""Weather metrics. Rows are targets and columns are predictions."""
import csv
import json

from pathlib import Path

import yaml
from PIL import Image, ImageDraw, ImageFont


def weather_names(root, count):
    with (Path(root) / "data.yaml").open(encoding="utf-8-sig") as stream:
        raw = yaml.safe_load(stream)["weather_names"]
    mapping = {int(k): str(v) for k, v in raw.items()}
    if len(raw) != count or set(mapping) != set(range(count)) or len(set(mapping.values())) != count:
        raise ValueError("weather_names must contain distinct names for IDs 0..num_classes-1")
    return [mapping[i] for i in range(count)]




class WeatherReport:
    def __init__(self, names):
        self.names = list(names)
        n = len(names)
        self.matrix = [[0] * n for _ in names]
        self.psnr = [0.0] * n
        self.ssim = [0.0] * n

    def update(self, targets, predictions, psnr, ssim):
        for y, p, db, score in zip(targets, predictions, psnr, ssim, strict=True):
            if not (0 <= y < len(self.names) and 0 <= p < len(self.names)):
                raise ValueError(f"Invalid labels: target={y}, prediction={p}")
            self.matrix[y][p] += 1
            self.psnr[y] += db
            self.ssim[y] += score

    def summary(self):
        rows = []
        for i, name in enumerate(self.names):
            support = sum(self.matrix[i])
            predicted = sum(row[i] for row in self.matrix)
            tp = self.matrix[i][i]
            rows.append(dict(
                class_id=i, weather=name, count=support, predicted_count=predicted,
                psnr=self.psnr[i] / support if support else None,
                ssim=self.ssim[i] / support if support else None,
                accuracy_pct=100 * tp / support if support else None,
                precision=tp / predicted if predicted else 0.0,
                recall=tp / support if support else 0.0,
                f1=2 * tp / (support + predicted) if support + predicted else 0.0,
            ))
        total = sum(row["count"] for row in rows)
        if not total:
            raise ValueError("No samples to evaluate")
        return dict(samples=total, weather_names=self.names, by_weather=rows,
                    confusion_matrix=self.matrix,
                    macro_f1=sum(row["f1"] for row in rows) / len(rows))

    def save(self, directory, **info):
        result = {**info, **self.summary()}
        folder = Path(directory)
        folder.mkdir(parents=True, exist_ok=False)
        with (folder / "metrics.json").open("w", encoding="utf-8") as stream:
            json.dump(result, stream, indent=2, ensure_ascii=False, allow_nan=False)
        with (folder / "by_weather.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=result["by_weather"][0].keys())
            writer.writeheader()
            writer.writerows(result["by_weather"])
        with (folder / "confusion_matrix.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["actual / predicted", *self.names])
            for name, row in zip(self.names, self.matrix):
                writer.writerow([name, *row])
        self._plot(folder / "confusion_matrix.png")
        return result

    def _plot(self, path):
        try:
            font = ImageFont.truetype("malgun.ttf", 18)
        except OSError:
            font = ImageFont.load_default()
        n = len(self.names)
        w = max(128, int(max(font.getlength(s) for s in self.names)) + 28)
        image = Image.new("RGB", (w * (n + 1) + 20, 116 + n * 76), "white")
        draw = ImageDraw.Draw(image)
        draw.text((18, 13), "Confusion matrix   /   Rows: actual    Columns: predicted", font=font, fill="#122448")
        peak = max(map(max, self.matrix))
        for i, name in enumerate(self.names):
            draw.text((w // 2, 136 + i * 76), name, font=font, fill="#122448", anchor="mm")
            draw.text((w + i * w + w // 2, 73), name, font=font, fill="#122448", anchor="mm")
            for j, count in enumerate(self.matrix[i]):
                x, y = w + j * w, 98 + i * 76
                t = count / peak
                color = tuple(round(a + (b - a) * t) for a, b in zip((239,245,252), (20,69,147)))
                draw.rectangle((x, y, x + w - 3, y + 73), fill=color)
                draw.text((x + w // 2, y + 38), str(count), font=font, anchor="mm",
                          fill="white" if t > 0.58 else "#122448")
        image.save(path)
