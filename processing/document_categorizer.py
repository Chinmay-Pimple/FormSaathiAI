
# ============================================
# FORMSAATHI AI
# DOCUMENT CATEGORISATION SYSTEM
# ============================================

CATEGORY_RULES = {

    "Address and Residence Proof": [
        1
    ],

    "Birth and Date of Birth Documents": [
        2, 4, 37, 42, 43
    ],

    "Non-ECR Eligibility": [
        3
    ],

    "Passport, Reissue and Cancellation": [
        5, 6, 11, 12, 26, 29, 44
    ],

    "Citizenship and Immigration": [
        7, 8, 9
    ],

    "Government Employment and Pension": [
        10, 15, 16, 45, 50, 51
    ],

    "Name, Marriage and Personal Changes": [
        13, 14, 31, 32, 33, 34, 35,
        38, 39, 40, 53, 55, 56, 57
    ],

    "Students and Overseas Education": [
        17, 18, 19, 27
    ],

    "Minors, Parents and Guardianship": [
        20, 21, 22, 23, 24, 25, 30,
        46, 47, 52, 54
    ],

    "Lost or Damaged Passport": [
        28, 49
    ],

    "Photograph Requirements": [
        36
    ],

    "Urgent and Out-of-Turn Applications": [
        41
    ],

    "Additional Supporting Documents": [
        48
    ]
}


# ============================================
# DOCUMENT 41 - STRUCTURED REQUIREMENTS
# ============================================

URGENT_APPLICATION_REQUIREMENTS = {

    "adults": {
        "age_condition": "18 years and above",
        "required_count": 3,

        "documents": [
            "Aadhaar Card / e-Aadhaar",
            "Electors Photo Identity Card (EPIC)",
            "Service Photo Identity Card",
            "SC / ST / OBC Certificate",
            "Arms License",
            "Pension Documents",
            "Last Passport issued (for re-issue only)",
            "Permanent Account Number (PAN)",
            "Bank Passbook / Kisan Passbook / Post Office Passbook",
            "Student Photo Identity Card",
            "Driving License",
            "Birth Certificate",
            "Ration Card"
        ]
    },

    "minors": {
        "age_condition": "Below 18 years",
        "required_count": 2,

        "documents": [
            "Aadhaar Card / e-Aadhaar",
            "Student Photo Identity Card",
            "Birth Certificate",
            "Ration Card",
            "Permanent Account Number (PAN)",
            "Last Passport issued (for re-issue only)"
        ]
    },

    "important_note": (
        "All above documents are required to be produced "
        "in original along with self-attested copies."
    )
}


# ============================================
# DOCUMENT CATEGORISATION
# ============================================

def categorize_documents(documents):
    """
    Assign each extracted document to one main category.

    Original document numbers and descriptions are preserved.
    """

    categorized = {}

    document_lookup = {
        document["document_number"]: document
        for document in documents
    }

    assigned_numbers = set()

    for category_name, document_numbers in CATEGORY_RULES.items():

        category_documents = []

        for number in document_numbers:

            if number in document_lookup and number not in assigned_numbers:

                document = document_lookup[number]

                category_documents.append({
                    "document_number": document["document_number"],
                    "original_text": document["original_text"]
                })

                assigned_numbers.add(number)

        if category_documents:
            categorized[category_name] = category_documents

    return categorized


# ============================================
# GET STRUCTURED URGENT APPLICATION RULES
# ============================================

def get_urgent_application_requirements():
    """
    Return separate requirements for adult and minor applicants.
    """

    return URGENT_APPLICATION_REQUIREMENTS.copy()


