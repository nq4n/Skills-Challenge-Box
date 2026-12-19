"""Task 3: inline-SVG QR generation."""

from utils.qr import qr_svg


def test_qr_svg_returns_svg():
    out = qr_svg("https://example.com/skills/python-basics/SCB-PYT-001-AB12CD")
    assert out.lstrip().lower().startswith("<svg")
    assert "</svg>" in out.lower()
    assert len(out) > 100
