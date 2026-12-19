"""QR code generation as inline SVG (pure-Python via segno)."""

import io

import segno


def qr_svg(data, scale=4):
    """Return an inline <svg> string encoding `data` (no XML declaration)."""
    buf = io.BytesIO()
    segno.make(data, error="m").save(buf, kind="svg", xmldecl=False, scale=scale)
    return buf.getvalue().decode("utf-8")
