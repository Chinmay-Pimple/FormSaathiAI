
import os
import shutil

from pathlib import Path
from PIL import Image, ImageOps, ImageEnhance
import pytesseract


# --------------------------------------------------
# TESSERACT CONFIGURATION
# --------------------------------------------------

def configure_tesseract():

    # First check environment variable
    custom_path = os.getenv("TESSERACT_CMD")

    if custom_path and Path(custom_path).exists():
        pytesseract.pytesseract.tesseract_cmd = custom_path
        return

    # Automatically find Tesseract on the system
    tesseract_path = shutil.which("tesseract")

    if tesseract_path:
        pytesseract.pytesseract.tesseract_cmd = tesseract_path
        return

    # Windows fallback
    windows_path = (
        r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    )

    if Path(windows_path).exists():
        pytesseract.pytesseract.tesseract_cmd = windows_path
        return

    raise RuntimeError(
        "Tesseract OCR is not installed or configured."
    )


# --------------------------------------------------
# IMAGE PREPROCESSING
# --------------------------------------------------

def preprocess_image(image):

    # Convert image to grayscale
    image = ImageOps.grayscale(image)

    # Improve contrast
    image = ImageOps.autocontrast(image)

    # Improve image sharpness
    image = ImageEnhance.Sharpness(image).enhance(2.0)

    # Improve contrast
    image = ImageEnhance.Contrast(image).enhance(1.5)

    # Upscale small images
    if image.width < 1500:
        scale = 1500 / image.width

        image = image.resize(
            (
                1500,
                int(image.height * scale)
            ),
            Image.Resampling.LANCZOS
        )

    return image


# --------------------------------------------------
# IMAGE TEXT EXTRACTION
# --------------------------------------------------

def extract_text_from_image(image_path):

    try:

        configure_tesseract()

        image_path = Path(image_path)

        if not image_path.exists():
            raise FileNotFoundError(
                f"Image not found: {image_path}"
            )

        with Image.open(image_path) as original_image:

            # Handle different image formats
            original_image = ImageOps.exif_transpose(
                original_image
            )

            original_image.load()

            processed_image = preprocess_image(
                original_image.copy()
            )

            # Detect installed OCR languages
            installed_languages = (
                pytesseract.get_languages(config="")
            )

            available_languages = [
                lang
                for lang in ["eng", "hin", "mar"]
                if lang in installed_languages
            ]

            if not available_languages:
                raise RuntimeError(
                    "No supported OCR language is installed."
                )

            language = "+".join(available_languages)

            print(
                "OCR languages being used:",
                language
            )

            extracted_text = (
                pytesseract.image_to_string(
                    processed_image,
                    lang=language,
                    config="--oem 3 --psm 6"
                )
            )

            processed_image.close()

            return extracted_text

    except Exception as e:

        print("IMAGE OCR ERROR:", repr(e))

        raise
