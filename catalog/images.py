from pathlib import Path

from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

MAX_IMAGE_BYTES = 2 * 1024 * 1024  # 2 MB
# Pillow's format name -> file extensions we accept for it
ALLOWED_FORMATS = {
    "JPEG": {".jpg", ".jpeg"},
    "PNG": {".png"},
    "WEBP": {".webp"},
}


def validate_image(upload):
    """
    Check an uploaded file. A Django form would do most of this for us.

    The filename and the content type both come from the client and can be
    false, so Pillow reads the file itself to find out what it really is.
    """
    if upload is None:
        raise ValidationError({"image": ["Send a file in the form field 'image'."]})
    if upload.size > MAX_IMAGE_BYTES:
        raise ValidationError({"image": ["The image must be 2 MB or smaller."]})

    try:
        image = Image.open(upload, formats=list(ALLOWED_FORMATS))
        image.verify()
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError):
        raise ValidationError({"image": ["Upload a valid JPEG, PNG or WebP image."]})

    if Path(upload.name).suffix.lower() not in ALLOWED_FORMATS[image.format]:
        raise ValidationError({"image": ["The file extension does not match the image type."]})

    upload.seek(0)  # Pillow moved the read position, and saving starts from it
