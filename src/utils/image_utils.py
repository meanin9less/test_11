"""
Image processing utilities
"""

from PIL import Image
import io
import base64
from typing import Tuple


def resize_image(
    image: Image.Image,
    max_size: int = 1024,
    maintain_aspect: bool = True
) -> Image.Image:
    """
    Resize image to maximum dimensions

    Args:
        image: PIL Image
        max_size: Maximum width or height
        maintain_aspect: Keep aspect ratio

    Returns:
        Resized image
    """
    if maintain_aspect:
        ratio = min(max_size / image.width, max_size / image.height)
        new_size = (int(image.width * ratio), int(image.height * ratio))
    else:
        new_size = (max_size, max_size)

    return image.resize(new_size, Image.Resampling.LANCZOS)


def image_to_base64(image: Image.Image, format: str = "PNG") -> str:
    """Convert PIL Image to base64 string"""
    buffer = io.BytesIO()
    image.save(buffer, format=format)
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode()


def base64_to_image(base64_string: str) -> Image.Image:
    """Convert base64 string to PIL Image"""
    image_data = base64.b64decode(base64_string)
    return Image.open(io.BytesIO(image_data))


def validate_image(image_data: bytes, max_size_mb: int = 10) -> bool:
    """
    Validate image data

    Args:
        image_data: Raw image bytes
        max_size_mb: Maximum file size in MB

    Returns:
        True if valid
    """
    # Check file size
    if len(image_data) > max_size_mb * 1024 * 1024:
        return False

    # Try to open image
    try:
        img = Image.open(io.BytesIO(image_data))
        img.verify()
        return True
    except Exception:
        return False


def ensure_rgb(image: Image.Image) -> Image.Image:
    """Convert image to RGB format"""
    if image.mode != "RGB":
        return image.convert("RGB")
    return image
