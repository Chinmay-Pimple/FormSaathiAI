from ocr.pdf_extractor import extract_text_from_pdf
from processing.text_preprocessor import clean_extracted_text
from processing.form_analyzer import extract_document_references


text = extract_text_from_pdf(
    r"uploads/passport_instructions.pdf"
)

cleaned_text = clean_extracted_text(text)

documents = extract_document_references(cleaned_text)

print("\nTOTAL DOCUMENTS:", len(documents))

print("\nDOCUMENT TITLES\n")

for document in documents:

    lines = document["original_text"].splitlines()

    title = lines[0] if lines else "[EMPTY DESCRIPTION]"

    print(
        f"Document {document['document_number']}: {title}"
    )

print("\nDOCUMENT EXTRACTION CHECK")

print(
    "All numbers present:",
    [d["document_number"] for d in documents]
    == list(range(1, 58))
)

print(
    "Empty descriptions:",
    [
        d["document_number"]
        for d in documents
        if not d["original_text"].strip()
    ]
)