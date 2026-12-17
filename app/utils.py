
from PIL import Image
from io import BytesIO
from django.core.files.base import ContentFile
import os


def convert_to_webp(image_file, quality=85):
    if not image_file:
        return image_file

    try:
        image = Image.open(image_file)

        # Preserve image orientation
        from PIL import ImageOps
        image = ImageOps.exif_transpose(image)

        # Convert unsupported color modes
        if image.mode not in ("RGB", "RGBA"):
            image = image.convert("RGBA" if "transparency" in image.info else "RGB")

        output = BytesIO()
        image.save(output, format="WEBP", quality=quality)
        output.seek(0)

        filename = os.path.splitext(image_file.name)[0] + ".webp"

        return ContentFile(output.read(), name=filename)

    except Exception as e:
        raise ValueError(f"Image conversion failed: {e}")
