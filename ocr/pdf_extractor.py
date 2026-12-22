
import pymupdf
import pytesseract
from PIL import Image

# Connect Python to Tesseract
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)


def extract_text_from_pdf(pdf_path):
    """
    Extract English, Hindi and Marathi text
    from digital and scanned PDF documents.
    """

    extracted_text = ""

    # Open PDF
    document = pymupdf.open(pdf_path)

    # Read every page
    for page_number, page in enumerate(document, start=1):

        # Try normal digital text extraction
        page_text = page.get_text().strip()

        # If no digital text exists, use OCR
        if not page_text:

            print(f"Running multilingual OCR on page {page_number}...")

            # Convert PDF page into an image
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

            # Recognize English, Hindi and Marathi
            page_text = pytesseract.image_to_string(
                image,
                lang="eng+hin+mar"
            )

            image.close()

        # Store extracted text
        extracted_text += f"\n--- Page {page_number} ---\n"
        extracted_text += page_text

    # Close PDF
    document.close()

    return extracted_text
