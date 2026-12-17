
import os

from django.db import models
from django.db.models.fields.files import ImageFieldFile

from .utils import convert_to_webp


class WebPImageFieldFile(ImageFieldFile):
    def save(self, name, content, save=True):
        if content and not name.lower().endswith(".webp"):
            converted = convert_to_webp(content, quality=85)
            name = os.path.splitext(name)[0] + ".webp"
            content = converted

        super().save(name, content, save)


class WebPImageField(models.ImageField):
    attr_class = WebPImageFieldFile
