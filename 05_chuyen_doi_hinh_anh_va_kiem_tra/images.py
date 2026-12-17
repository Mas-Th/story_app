from PIL import Image, ImageOps


def normalize(source, destination):
    with Image.open(source, formats=["JPEG", "PNG", "WEBP"]) as image:
        if image.width * image.height > 36_000_000 or image.is_animated:
            raise ValueError("Use one static image up to 36 megapixels")
        if min(image.size) < 128:
            raise ValueError("Shortest edge must be at least 128 pixels")
        image = ImageOps.exif_transpose(image).convert("RGBA")
        canvas = Image.new("RGB", image.size, "#071727")
        canvas.paste(image, mask=image.getchannel("A"))
        fitted = ImageOps.fit(canvas, (1280, 720), method=Image.Resampling.LANCZOS)
        fitted.save(destination, "JPEG", quality=93)
    with Image.open(destination) as result:
        if result.size != (1280, 720) or result.mode != "RGB":
            raise ValueError("Unexpected output format")
        result.verify()
