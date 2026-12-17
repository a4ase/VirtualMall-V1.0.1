
from PIL import Image
import os

MEDIA_FOLDER = "media"

for root, dirs, files in os.walk(MEDIA_FOLDER):

    for file in files:

        if file.lower().endswith(('.jpg', '.jpeg', '.png')):

            image_path = os.path.join(root, file)

            try:
                img = Image.open(image_path).convert("RGB")

                webp_path = os.path.splitext(image_path)[0] + ".webp"

                img.save(
                    webp_path,
                    "WEBP",
                    quality=80,
                    method=6
                )

                print("Converted:", webp_path)

            except Exception as e:
                print("Error:", image_path, e)
