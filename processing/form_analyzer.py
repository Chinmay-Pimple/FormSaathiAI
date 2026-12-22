
import re


# ============================================
# DOCUMENT TYPE DETECTION
# ============================================

def detect_document_type(text):
    """
    Identify whether the uploaded document is an
    application form, instruction booklet or general document.
    """

    content = text.lower()

    instruction_markers = [
        "overall list of documents",
        "general instructions",
        "instructions for filling",
        "where to apply",
        "list of documents",
        "passport instruction booklet",
        "fee list",
        "photograph do's and don'ts",
        "photograph dos and don'ts"
    ]

    instruction_score = sum(
        marker in content for marker in instruction_markers
    )

    if instruction_score >= 2:
        return "instruction_booklet"

    form_markers = [
        "applicant's details",
        "applicant details",
        "surname",
        "given name",
        "date of birth",
        "place of birth",
        "present residential address",
        "permanent residential address"
    ]

    form_score = sum(
        marker in content for marker in form_markers
    )

    if "application form" in content and form_score >= 3:
        return "application_form"

    return "general_document"


# ============================================
# DOCUMENT OVERVIEW
# ============================================

def analyze_document(text):
    """
    Generate a simple overview of the uploaded document.
    """

    document_type = detect_document_type(text)

    content = text.lower()

    has_guidance = any(
        phrase in content
        for phrase in [
            "general instructions",
            "instructions for filling",
            "how to apply",
            "where to apply"
        ]
    )

    has_document_list = any(
        phrase in content
        for phrase in [
            "overall list of documents",
            "list of documents",
            "supporting documents"
        ]
    )

    has_annexures = (
        "annexure" in content
        or "annex." in content
    )

    if document_type == "instruction_booklet":
        message = (
            "This document contains application guidance "
            "and supporting information. It does not appear "
            "to be a filled applicant form."
        )

    elif document_type == "application_form":
        message = (
            "This document appears to be an application form. "
            "Its form fields can be examined separately."
        )

    else:
        message = (
            "This is a general document. Its extracted "
            "information is available for review."
        )

    return {
        "document_type": document_type,
        "has_applicant_fields": document_type == "application_form",
        "has_application_guidance": has_guidance,
        "has_document_list": has_document_list,
        "has_annexures": has_annexures,
        "message": message
    }


# ============================================
# FORM FIELD EXTRACTION
# ============================================

def extract_form_fields(text, document_type=None):
    """
    Extract applicant fields only from documents
    identified as application forms.
    """

    if document_type is None:
        document_type = detect_document_type(text)

    if document_type != "application_form":
        return {}

    fields = {}

    for line in text.splitlines():

        line = line.strip()

        if ":" not in line:
            continue

        parts = line.split(":", 1)

        field_name = parts[0].strip()
        field_value = parts[1].strip()

        # Ignore empty or excessively long labels
        if not field_name or len(field_name) > 60:
            continue

        # Avoid treating complete sentences as field names
        if any(mark in field_name for mark in [".", "?", "!"]):
            continue

        if field_value:
            fields[field_name] = field_value

    return fields


# ============================================
# DOCUMENT REFERENCE EXTRACTION
# ============================================

def extract_document_references(text):
    """
    Extract the 57 document entries from Table 3 only.
    Stop when Section E (Fee List) begins.
    Remove page markers without changing document wording.
    """

    lines = text.splitlines()

    documents = []
    current_document = None
    inside_document_table = False

    number_pattern = re.compile(r"^\s*(\d{1,2})\.\s*$")
    page_pattern = re.compile(
        r"^Page\s+\d+\s+of\s+\d+$",
        re.IGNORECASE
    )

    def save_current_document():

        nonlocal current_document

        if current_document is not None:

            original_text = "\n".join(
                current_document["lines"]
            ).strip()

            documents.append({
                "document_number": current_document["number"],
                "original_text": original_text
            })

            current_document = None

    for line in lines:

        cleaned_line = line.strip()

        if "Table 3: Overall List of Documents" in cleaned_line:
            inside_document_table = True
            continue

        if not inside_document_table:
            continue

        if cleaned_line == "E.":
            save_current_document()
            break

        match = number_pattern.match(cleaned_line)

        if match:

            number = int(match.group(1))

            if 1 <= number <= 57:

                save_current_document()

                current_document = {
                    "number": number,
                    "lines": []
                }

                continue

        if cleaned_line.startswith("--- Page "):
            continue

        if page_pattern.match(cleaned_line):
            continue

        if cleaned_line in {
            "Document No.",
            "List of Documents"
        }:
            continue

        if current_document is not None and cleaned_line:
            current_document["lines"].append(cleaned_line)

    save_current_document()

    return documents
