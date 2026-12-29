
import os
import shutil
import logging

import pymupdf
import pytesseract

from PIL import Image, ImageOps, ImageEnhance


logger = logging.getLogger(__name__)


def configure_tesseract():
    """
    Configure Tesseract for both Windows and Linux (Render).
    """

    custom_path = os.getenv("TESSERACT_CMD")

    if custom_path and os.path.isfile(custom_path):
        pytesseract.pytesseract.tesseract_cmd = custom_path
        return

    tesseract_path = shutil.which("tesseract")

    if tesseract_path:
        pytesseract.pytesseract.tesseract_cmd = tesseract_path
        return

    windows_path = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

    if os.path.isfile(windows_path):
        pytesseract.pytesseract.tesseract_cmd = windows_path
        return

    raise RuntimeError(
        "Tesseract OCR is not installed or not available in PATH."
    )


def preprocess_image(image):
    """
    Improve image quality before OCR.
    """

    processed = ImageOps.grayscale(image)
    processed = ImageOps.autocontrast(processed)

    processed = ImageEnhance.Contrast(processed).enhance(1.5)
    processed = ImageEnhance.Sharpness(processed).enhance(2.0)

    return processed


def extract_text_from_pdf(pdf_path):
    """
    Extract digital text and OCR scanned PDF pages.
    Supports English, Hindi and Marathi.
    """

    document = None

    try:
        if not os.path.isfile(pdf_path):
            raise FileNotFoundError(
                f"PDF file not found: {pdf_path}"
            )

        configure_tesseract()

        available_languages = set(
            pytesseract.get_languages(config="")
        )

        requested_languages = ["eng", "hin", "mar"]

        selected_languages = [
            language
            for language in requested_languages
            if language in available_languages
        ]

        if not selected_languages:
            raise RuntimeError(
                "No supported Tesseract language data is installed."
            )

        ocr_language = "+".join(selected_languages)

        document = pymupdf.open(pdf_path)

        if document.needs_pass:
            raise ValueError(
                "This PDF is password protected."
            )

        if document.page_count == 0:
            raise ValueError("The PDF contains no pages.")

        extracted_pages = []

        for page_number, page in enumerate(document, start=1):

            print(f"Processing PDF page {page_number}...")

            page_text = page.get_text("text").strip()

            # OCR scanned pages or pages with very little digital text.
            if not page_text or len(page_text) < 120:

                print(
                    f"Running multilingual OCR on page {page_number}..."
                )

                pix = page.get_pixmap(
                    dpi=300,
                    colorspace=pymupdf.csRGB,
                    alpha=False
                )

                image = Image.frombytes(
                    "RGB",
                    [pix.width, pix.height],
                    pix.samples
                )

                processed_image = None

                try:
                    processed_image = preprocess_image(image)

                    ocr_text = pytesseract.image_to_string(
                        processed_image,
                        lang=ocr_language,
                        config="--oem 3 --psm 6"
                    ).strip()

                    if ocr_text:
                        if page_text:
                            page_text += "\n" + ocr_text
                        else:
                            page_text = ocr_text

                finally:
                    if processed_image is not None:
                        processed_image.close()

                    image.close()

            extracted_pages.append(
                f"\n--- Page {page_number} ---\n{page_text}"
            )

        return "\n".join(extracted_pages)

    except Exception:
        logger.exception(
            "PDF text extraction failed for %s",
            pdf_path
        )
        raise

    finally:
        if document is not None:
            document.close()
