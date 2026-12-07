"""Write index.html in the data folder: latest spectrograms first, plus the prediction."""

import html
from pathlib import Path


def write_index(data_dir, max_images=96):
    data_dir = Path(data_dir)
    pngs = sorted(data_dir.glob("*/*.png"), reverse=True)[:max_images]
    pred = data_dir / "prediction.txt"
    pred_text = pred.read_text() if pred.exists() else "(no prediction yet)"
    # Io-related windows (marked "*") in bold yellow
    pred_html = "\n".join(
        f'<b style="color:#ffd24a">{html.escape(ln)}</b>' if ln.lstrip().startswith("*")
        else html.escape(ln) for ln in pred_text.splitlines())
    items = "\n".join(
        f'<figure><a href="{html.escape(str(p.relative_to(data_dir)))}">'
        f'<img loading="lazy" src="{html.escape(str(p.relative_to(data_dir)))}"></a>'
        f"<figcaption>{html.escape(p.stem)}</figcaption></figure>"
        for p in pngs)
    page = f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="300">
<title>radio-shams</title>
<style>
body {{ font-family: sans-serif; background: #111; color: #ddd; margin: 16px; }}
img {{ width: 100%; max-width: 1200px; }}
pre {{ background: #222; padding: 8px; overflow-x: auto; }}
figure {{ margin: 0 0 24px 0; }}
</style></head><body>
<h1>radio-shams</h1>
<h2>Espectrogramas</h2>
{items or "<p>(nenhum ainda)</p>"}
<h2>Previsão: o que dá para captar daqui</h2>
<pre>{pred_html}</pre>
</body></html>
"""
    (data_dir / "index.html").write_text(page, encoding="utf-8")
