
from PIL import Image
import pytesseract


# Connect Python to Tesseract OCR
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)


def extract_text_from_image(image_path):
    """
    Extract English, Hindi and Marathi text from images.
    """

    # Open the image
    image = Image.open(image_path)

    # Recognize multilingual text
    extracted_text = pytesseract.image_to_string(
        image,
        lang="eng+hin+mar"
    )

    # Close the image
    image.close()

    return extracted_text
