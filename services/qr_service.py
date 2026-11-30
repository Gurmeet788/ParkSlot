"""QR code image generation and token helpers."""

import hmac
import hashlib
import io
import secrets

import qrcode
import qrcode.image.pil


def make_qr_png(token: str) -> bytes:
    """Return PNG bytes of a QR code encoding the given token string."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(token)
    qr.make(fit=True)
    img = qr.make_image(image_factory=qrcode.image.pil.PilImage)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def generate_token(booking_id: str, secret: str) -> str:
    """Generate a deterministic HMAC-signed token bound to a booking ID and nonce."""
    nonce = secrets.token_hex(8)
    payload = f"{booking_id}:{nonce}"
    sig = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()[:16]
    return f"{payload}:{sig}"


def verify_token(token: str, secret: str) -> str | None:
    """Verify a signed token and return the booking_id if valid, else None."""
    parts = token.split(":")
    if len(parts) != 3:
        return None
    booking_id, nonce, sig = parts
    payload = f"{booking_id}:{nonce}"
    expected = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()[:16]
    if hmac.compare_digest(sig, expected):
        return booking_id
    return None
