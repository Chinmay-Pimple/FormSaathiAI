
from ocr.pdf_extractor import extract_text_from_pdf
from processing.text_preprocessor import clean_extracted_text
from processing.form_analyzer import extract_document_references
from processing.document_categorizer import categorize_documents


# Step 1: Extract text from the PDF
text = extract_text_from_pdf(
    r"uploads/passport_instructions.pdf"
)

# Step 2: Clean extracted text
cleaned_text = clean_extracted_text(text)

# Step 3: Extract all 57 documents
documents = extract_document_references(cleaned_text)

# Step 4: Categorise documents
categorized_documents = categorize_documents(documents)


# Step 5: Display results
print("\n========== FORM SAATHI AI ==========")
print("DOCUMENT CATEGORISATION RESULTS")
print("===================================\n")

for category, entries in categorized_documents.items():

    print(f"\n{category}")
    print("-" * 50)

    for entry in entries:

        print(
            f"\nDocument {entry['document_number']}:"
        )

        print(entry["original_text"])


# Step 6: Summary
print("\n========== SUMMARY ==========")

print("Total extracted documents:", len(documents))

print("Total categories:", len(categorized_documents))

assigned_numbers = set()

for entries in categorized_documents.values():

    for entry in entries:
        assigned_numbers.add(entry["document_number"])

print("Unique documents categorised:", len(assigned_numbers))

print(
    "Documents not categorised:",
    sorted(
        set(range(1, 58)) - assigned_numbers
    )
)

print("=============================")
