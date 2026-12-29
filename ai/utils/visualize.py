def save_plot_png(file, chart, raster):
    """ultralytics가 만든 SVG 그림을 PNG로 바꿔 저장한다."""
    raster().save(file.with_suffix(".png"))
    file.unlink(missing_ok=True)
