
import re


def clean_extracted_text(text):
    """
    Clean and organize text extracted from forms using OCR.
    """

    cleaned_lines = []

    for line in text.splitlines():

        line = line.strip()

        # Remove unwanted pipe characters at the end of OCR lines
        line = line.rstrip("|").strip()

        # Remove unnecessary spaces and tabs
        line = re.sub(r"[ \t]+", " ", line)

        if line:
            cleaned_lines.append(line)

    return "\n".join(cleaned_lines)
