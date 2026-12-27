"""Build the cover images used by the blog cards.

Three covers are produced at 1200 x 800 (3:2), all derived from Tim's own
course projects:

* cover-iris.png    - Project 2's iris classifier chart
                      (same split, scaler and logistic-regression model).
* cover-encoder.svg - Project 1's images -> patches -> tokens -> 512-d
                      output token pipeline, with the real first ten values
                      from output_tokens.npz.
* cover-notebook.svg - neutral fallback for posts written from the web form.

Usage:
    python scripts/make_covers.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.datasets import load_iris
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

BLOG_DIR = Path(__file__).resolve().parents[1]
WORKSPACE = BLOG_DIR.parent
OUT = BLOG_DIR / "blogs" / "static" / "blogs" / "img"
PROJECT1 = WORKSPACE / "项目1" / "project1-numpy-student"

BG = "#f5f1e6"
INK = "#20302a"
MUTED = "#5f6f63"


def make_iris_cover():
    """Render the Project 2 logistic-regression regions on a 3:2 card cover."""
    iris = load_iris()
    X, y = iris.data[:, 2:4], iris.target
    train, val = train_test_split(
        np.arange(len(y)), test_size=0.3, stratify=y, random_state=42
    )
    scaler = StandardScaler().fit(X[train])
    model = LogisticRegression(max_iter=500).fit(scaler.transform(X[train]), y[train])
    val_pred = model.predict(scaler.transform(X[val]))
    val_acc = model.score(scaler.transform(X[val]), y[val])
    correct = int((val_pred == y[val]).sum())
    print(f"Project 2 logistic regression validation accuracy: {val_acc:.3f}")

    xx, yy = np.meshgrid(np.linspace(0.6, 7.3, 360), np.linspace(-0.1, 2.8, 220))
    grid = np.c_[xx.ravel(), yy.ravel()]
    proba = model.predict_proba(scaler.transform(grid))
    region = model.classes_[proba.argmax(1)].reshape(xx.shape)

    colors = ["#4a77b2", "#d4823f", "#3f7d5c"]
    tints = ["#dfe8f2", "#f7e3d2", "#dfeadf"]

    fig = plt.figure(figsize=(8, 16 / 3), dpi=150)
    fig.patch.set_facecolor(BG)
    ax = fig.add_axes([0.086, 0.185, 0.874, 0.615])
    ax.set_facecolor(BG)

    ax.contourf(
        xx, yy, region, levels=[-0.5, 0.5, 1.5, 2.5], colors=tints, alpha=0.9
    )
    ax.grid(color="#e2ddcd", linewidth=0.6, alpha=0.85)
    ax.set_axisbelow(True)

    for cls, name in enumerate(iris.target_names):
        mask = y == cls
        ax.scatter(
            X[mask, 0],
            X[mask, 1],
            s=54,
            color=colors[cls],
            edgecolor="#1f2b24",
            linewidth=0.75,
            label=name.capitalize(),
            zorder=3,
        )

    ax.set_xlim(0.6, 7.3)
    ax.set_ylim(-0.1, 2.75)
    ax.set_xlabel("Petal length (cm)", fontsize=16.5, color=INK, labelpad=6)
    ax.set_ylabel("Petal width (cm)", fontsize=16.5, color=INK, labelpad=6)
    ax.tick_params(colors=MUTED, labelsize=12.5, length=0, pad=5)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#cfc9b8")
    ax.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.035),
        ncol=3,
        frameon=False,
        fontsize=15,
        handletextpad=0.45,
        columnspacing=2.6,
        labelcolor=INK,
    )

    # Small editorial captions on the outer paper margin
    fig.text(
        0.055,
        0.955,
        "PETAL LENGTH \u00d7 PETAL WIDTH",
        fontsize=11.5,
        fontweight="bold",
        color="#4d6b5a",
        ha="left",
        va="center",
    )
    fig.text(
        0.945,
        0.955,
        "IRIS \u00b7 150 FLOWERS",
        fontsize=11.5,
        fontweight="bold",
        color="#4d6b5a",
        ha="right",
        va="center",
    )
    fig.text(
        0.055,
        0.046,
        "Each dot is one flower \u00b7 shading = predicted class",
        fontsize=11,
        color=MUTED,
        ha="left",
        va="center",
    )
    fig.text(
        0.945,
        0.046,
        f"validation accuracy {val_acc:.3f} ({correct}/{len(val)})",
        fontsize=11,
        color=MUTED,
        ha="right",
        va="center",
    )

    fig.savefig(OUT / "cover-iris.png", dpi=150, facecolor=BG)
    plt.close(fig)


# --------------------------------------------------------------------------
# SVG covers (1200 x 800)
# --------------------------------------------------------------------------

SVG_START = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 800" '
    'width="1200" height="800" role="img" aria-label="{label}">'
)

KICKER = (
    'font-family="Inter, Segoe UI, Arial, sans-serif" font-size="19" '
    'font-weight="700" letter-spacing="3" fill="#4d6b5a" text-anchor="middle"'
)
CAPTION = (
    'font-family="Inter, Segoe UI, Arial, sans-serif" font-size="17.5" '
    'font-weight="700" letter-spacing="1.7" fill="#4d6b5a" text-anchor="middle"'
)
MONO = (
    'font-family="Consolas, Menlo, DejaVu Sans Mono, monospace" font-size="21" '
    'fill="#3c4b41"'
)
NOTE = (
    'font-family="Consolas, Menlo, DejaVu Sans Mono, monospace" font-size="15" '
    'fill="#7c867e" text-anchor="middle"'
)


def _scene_224():
    """Flat landscape used both as the full image and as the 49 patches."""
    return """
    <g id="scene224">
      <rect width="224" height="224" fill="#f7f0df"/>
      <circle cx="168" cy="52" r="30" fill="#e3a25c"/>
      <path d="M0 150 C 38 126, 82 130, 120 146 C 154 160, 192 144, 224 128 L224 224 L0 224 Z" fill="#a9c0a6"/>
      <path d="M0 184 C 48 162, 112 170, 162 182 C 186 188, 206 186, 224 178 L224 224 L0 224 Z" fill="#7fa088"/>
      <rect x="44" y="138" width="76" height="50" fill="#d98545"/>
      <path d="M36 138 L82 104 L128 138 Z" fill="#b9603a"/>
      <rect x="74" y="160" width="18" height="28" fill="#f6e8d2"/>
      <rect x="54" y="150" width="13" height="12" fill="#f6e8d2"/>
      <rect x="98" y="150" width="13" height="12" fill="#f6e8d2"/>
      <rect x="161" y="150" width="9" height="42" fill="#6b4a33"/>
      <circle cx="165" cy="132" r="25" fill="#3f6d55"/>
      <circle cx="148" cy="146" r="16" fill="#4f7d63"/>
      <circle cx="182" cy="146" r="15" fill="#4f7d63"/>
      <ellipse cx="20" cy="204" rx="26" ry="15" fill="#5f8a70"/>
      <ellipse cx="206" cy="210" rx="22" ry="12" fill="#5f8a70"/>
    </g>
    """


def _arrow(x1, x2, y):
    return (
        f'<line x1="{x1}" y1="{y}" x2="{x2 - 12}" y2="{y}" stroke="#6f8a76" '
        'stroke-width="3" stroke-linecap="round" stroke-dasharray="1.5 9"/>'
        f'<path d="M{x2 - 17} {y - 9} L{x2} {y} L{x2 - 17} {y + 9} Z" fill="#6f8a76"/>'
    )


def make_encoder_cover():
    """Project 1: one 224x224 image -> 49 patches -> 50 tokens -> 512 numbers."""
    with np.load(PROJECT1 / "output_tokens.npz", allow_pickle=False) as data:
        values = data["output_tokens"][0][:10].astype(float)
    print("Project 1 output token[0][:10]:", np.round(values, 4).tolist())

    parts = [SVG_START.format(label="From one image to a 512-number output token")]
    parts.append("<defs>")
    parts.append(
        '<clipPath id="photoClip"><rect x="60" y="240" width="280" height="280" rx="20"/></clipPath>'
    )
    parts.append(_scene_224())
    parts.append("</defs>")
    parts.append(f'<rect width="1200" height="800" fill="{BG}"/>')

    # Editorial header
    parts.append(
        '<line x1="60" y1="139" x2="290" y2="139" stroke="#d9d2c0" stroke-width="1.5"/>'
        '<line x1="900" y1="139" x2="1140" y2="139" stroke="#d9d2c0" stroke-width="1.5"/>'
    )
    parts.append(
        f'<text x="600" y="146" {KICKER}>A VISION ENCODER, REBUILT WITH NUMPY</text>'
    )

    # 1. full image
    parts.append(
        '<g clip-path="url(#photoClip)">'
        '<svg x="60" y="240" width="280" height="280" viewBox="0 0 224 224" preserveAspectRatio="xMidYMid slice">'
        '<use href="#scene224"/></svg></g>'
    )
    parts.append(
        '<rect x="60" y="240" width="280" height="280" rx="20" fill="none" stroke="#ded7c5" stroke-width="1.5"/>'
    )
    parts.append(f'<text x="200" y="598" {CAPTION}>ONE 224 × 224 IMAGE</text>')

    # 2. arrow -> 49 patches
    parts.append(_arrow(362, 452, 380))
    tx0, ty0, tile, gap = 480, 219, 40, 7
    for row in range(7):
        for col in range(7):
            x = tx0 + col * (tile + gap)
            y = ty0 + row * (tile + gap)
            parts.append(
                f'<svg x="{x}" y="{y}" width="{tile}" height="{tile}" '
                f'viewBox="{col * 32} {row * 32} 32 32" preserveAspectRatio="none">'
                '<use href="#scene224"/></svg>'
            )
    parts.append(
        f'<rect x="{tx0 - 12}" y="{ty0 - 12}" width="{7 * tile + 6 * gap + 24}" '
        f'height="{7 * tile + 6 * gap + 24}" rx="18" fill="none" stroke="#ded7c5" stroke-width="1.5"/>'
    )
    parts.append(f'<text x="640" y="598" {CAPTION}>49 PATCHES OF 32 × 32</text>')

    # 3. arrow -> output token with real numbers
    parts.append(_arrow(830, 894, 380))
    track_x, track_w, row_h, row_gap, top = 910, 124, 22, 10, 225
    max_abs = float(np.abs(values).max())
    for i, value in enumerate(values):
        y = top + i * (row_h + row_gap)
        width = 14 + abs(value) / max_abs * (track_w - 14)
        color = "#3f7d5c" if value >= 0 else "#cf7f4a"
        text = f"{value:+.4f}".replace("+", "＋").replace("-", "−")
        parts.append(
            f'<rect x="{track_x}" y="{y:.1f}" width="{track_w}" height="{row_h}" rx="{row_h / 2}" fill="#e7e1d3"/>'
        )
        parts.append(
            f'<rect x="{track_x}" y="{y:.1f}" width="{width:.1f}" height="{row_h}" rx="{row_h / 2}" fill="{color}"/>'
        )
        parts.append(
            f'<text x="{track_x + track_w + 14}" y="{y + 16:.1f}" {MONO}>{text}</text>'
        )
    parts.append(f'<text x="1022" y="598" {CAPTION}>50 TOKENS · 512 VALUES</text>')

    parts.append(
        f'<text x="600" y="748" {NOTE}>first ten of 512 values · output_tokens.npz</text>'
    )
    parts.append("</svg>")
    (OUT / "cover-encoder.svg").write_text("\n".join(parts), encoding="utf-8")


SPRIG_SHAPES = """
  <path d="M52 330 C 34 250, 40 160, 108 34" fill="none" stroke="#7d9078" stroke-width="5" stroke-linecap="round"/>
  <ellipse cx="52" cy="286" rx="36" ry="19" fill="#8fa489" transform="rotate(-28 52 286)"/>
  <ellipse cx="36" cy="222" rx="38" ry="20" fill="#7f977c" transform="rotate(-52 36 222)"/>
  <ellipse cx="84" cy="184" rx="36" ry="18" fill="#8fa489" transform="rotate(22 84 184)"/>
  <ellipse cx="48" cy="132" rx="36" ry="19" fill="#7f977c" transform="rotate(-40 48 132)"/>
  <ellipse cx="100" cy="98" rx="34" ry="17" fill="#8fa489" transform="rotate(16 100 98)"/>
  <ellipse cx="108" cy="34" rx="28" ry="14" fill="#7f977c" transform="rotate(42 108 34)"/>
"""


def make_notebook_cover():
    """Fallback cover for posts published from the web form (1200 x 800)."""
    s = [
        SVG_START.format(label="An open notebook with a sprig of leaves"),
        f'<rect width="1200" height="800" fill="{BG}"/>',
        # soft backdrop circle
        '<circle cx="530" cy="400" r="292" fill="#ebe5d4"/>',
        # notebook
        '<g transform="rotate(-3 522 400)">',
        '<rect x="297" y="218" width="470" height="386" rx="22" fill="#d3cbb8"/>',
        '<rect x="287" y="208" width="470" height="386" rx="22" fill="#fdfbf5" stroke="#ded8c8" stroke-width="2"/>',
        '<line x1="522" y1="208" x2="522" y2="594" stroke="#e4decf" stroke-width="2"/>',
        # left page
        '<rect x="317" y="250" width="150" height="18" rx="9" fill="#3f7d5c"/>',
        '<rect x="317" y="298" width="170" height="10" rx="5" fill="#e5dfd0"/>',
        '<rect x="317" y="324" width="162" height="10" rx="5" fill="#e5dfd0"/>',
        '<rect x="317" y="350" width="124" height="10" rx="5" fill="#e5dfd0"/>',
        '<rect x="317" y="396" width="118" height="10" rx="5" fill="#cf7f4a"/>',
        '<rect x="317" y="432" width="172" height="10" rx="5" fill="#e5dfd0"/>',
        '<rect x="317" y="458" width="142" height="10" rx="5" fill="#e5dfd0"/>',
        # right page
        '<rect x="547" y="254" width="152" height="10" rx="5" fill="#e5dfd0"/>',
        '<rect x="547" y="280" width="162" height="10" rx="5" fill="#e5dfd0"/>',
        '<rect x="547" y="306" width="120" height="10" rx="5" fill="#e5dfd0"/>',
        '<rect x="547" y="332" width="150" height="10" rx="5" fill="#e5dfd0"/>',
        '<rect x="547" y="396" width="160" height="10" rx="5" fill="#e5dfd0"/>',
        '<rect x="547" y="422" width="140" height="10" rx="5" fill="#e5dfd0"/>',
        '<rect x="547" y="448" width="158" height="10" rx="5" fill="#e5dfd0"/>',
        '<rect x="676" y="566" width="26" height="68" rx="4" fill="#cf7f4a"/>',
        "</g>",
        # sprig to the right
        '<g transform="translate(878 172) scale(1) rotate(5)">',
        SPRIG_SHAPES,
        "</g>",
        "</svg>",
    ]
    (OUT / "cover-notebook.svg").write_text("\n".join(s), encoding="utf-8")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    make_iris_cover()
    make_encoder_cover()
    make_notebook_cover()
    for name in ("cover-iris.png", "cover-encoder.svg", "cover-notebook.svg"):
        path = OUT / name
        print(f"wrote {path.relative_to(BLOG_DIR)} ({path.stat().st_size / 1024:.1f} KB)")
