
 // ============================================
 // FORMSAATHI AI - FRONTEND JAVASCRIPT
 // ============================================


// 1. GET HTML ELEMENTS

const fileInput = document.getElementById("fileInput");
const languageSelect = document.getElementById("language");
const explainButton = document.getElementById("explainButton");
const statusMessage = document.getElementById("statusMessage");

const documentName = document.getElementById("documentName");

const originalDocumentSection = document.getElementById("originalDocumentSection");
const originalPdfViewer = document.getElementById("originalPdfViewer");
const originalImageContainer = document.getElementById("originalImageContainer");
const originalImageViewer = document.getElementById("originalImageViewer");

const explanation = document.getElementById("explanation");
const extractedText = document.getElementById("extractedText");
const formFields = document.getElementById("formFields");


// ============================================
// 2. LOGOUT FUNCTIONALITY
// ============================================

const logoutButton = document.getElementById("logoutButton");

if (logoutButton) {
    logoutButton.addEventListener("click", async function () {

        const confirmLogout = confirm(
            "Are you sure you want to logout?"
        );

        if (!confirmLogout) return;

        logoutButton.disabled = true;
        logoutButton.textContent = "Logging out...";

        try {
            const response = await fetch("/auth/logout", {
                method: "POST",
                credentials: "same-origin"
            });

            if (!response.ok) {
                throw new Error("Logout failed. Please try again.");
            }

            // Redirect to login after successful logout
            window.location.replace("/login");

        } catch (error) {
            console.error("Logout error:", error);

            alert(error.message);

            logoutButton.disabled = false;
            logoutButton.textContent = "↪ Logout";
        }
    });
}


// ============================================
// 3. GET RESULTS SECTION
// ============================================

const resultsSection =
    document.getElementById("resultsSection") ||
    document.getElementById("results") ||
    document.querySelector(".results-section");


// ============================================
// 4. CREATE DYNAMIC SECTIONS
// ============================================

const urgentSection = document.createElement("section");
urgentSection.id = "urgentRequirements";
urgentSection.className = "urgent-requirements";
urgentSection.hidden = true;

const categorySection = document.createElement("section");
categorySection.id = "categorizedDocuments";
categorySection.className = "categorized-documents";
categorySection.hidden = true;

if (resultsSection) {
    resultsSection.appendChild(urgentSection);
    resultsSection.appendChild(categorySection);
}


// ============================================
// 5. SAFE HTML ESCAPING
// ============================================

function escapeHTML(value) {
    return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}


// ============================================
// 6. SIMPLE MARKDOWN DISPLAY FOR GEMINI
// ============================================

function renderMarkdown(text) {

    if (!text) {
        return "No explanation available.";
    }

    const lines = String(text).split("\n");

    let html = "";
    let insideList = false;

    function closeList() {
        if (insideList) {
            html += "</ul>";
            insideList = false;
        }
    }

    for (const originalLine of lines) {

        const line = originalLine.trim();

        if (!line) {
            closeList();
            continue;
        }

        if (line.startsWith("### ")) {
            closeList();
            html += `<h4>${escapeHTML(line.substring(4))}</h4>`;
        }

        else if (line.startsWith("## ")) {
            closeList();
            html += `<h3>${escapeHTML(line.substring(3))}</h3>`;
        }

        else if (line.startsWith("# ")) {
            closeList();
            html += `<h2>${escapeHTML(line.substring(2))}</h2>`;
        }

        else if (/^[-*]\s+/.test(line)) {

            if (!insideList) {
                html += "<ul>";
                insideList = true;
            }

            html += `<li>${escapeHTML(line.replace(/^[-*]\s+/, ""))}</li>`;
        }

        else {
            closeList();
            html += `<p>${escapeHTML(line)}</p>`;
        }
    }

    closeList();

    // Apply bold formatting safely
    html = html.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");

    return html;
}


// ============================================
// 7. DISPLAY ORIGINAL PDF OR IMAGE
// ============================================

function displayOriginalDocument(filename) {

    const extension = filename.split(".").pop().toLowerCase();

    const documentURL = `/document/${encodeURIComponent(filename)}`;

    originalDocumentSection.hidden = false;

    if (extension === "pdf") {

        originalPdfViewer.src = documentURL;
        originalPdfViewer.hidden = false;
        originalImageContainer.hidden = true;

    } else {

        originalImageViewer.src = documentURL;
        originalPdfViewer.hidden = true;
        originalImageContainer.hidden = false;
    }
}


// ============================================
// 8. DISPLAY DETECTED FORM FIELDS
// ============================================

function displayFormFields(fields) {

    if (!formFields) return;

    if (!fields || Object.keys(fields).length === 0) {
        formFields.hidden = true;
        formFields.innerHTML = "";
        return;
    }

    let html = `
        <h3>Detected Form Fields</h3>
        <div class="detected-fields">
    `;

    for (const [key, value] of Object.entries(fields)) {

        const shown =
            typeof value === "object" && value !== null
                ? JSON.stringify(value)
                : value;

        html += `
            <div class="field-entry">
                <strong>${escapeHTML(key)}</strong>
                <p>${escapeHTML(shown)}</p>
            </div>
        `;
    }

    html += "</div>";

    formFields.innerHTML = html;
    formFields.hidden = false;
}


// ============================================
// 9. DISPLAY PYTHON-GENERATED DOCUMENT CATEGORIES
// ============================================

function displayCategories(categories) {

    if (!categorySection) return;

    if (!categories || Object.keys(categories).length === 0) {
        categorySection.hidden = true;
        categorySection.innerHTML = "";
        return;
    }

    let html = `
        <h2>Required Document Categories</h2>

        <p class="category-subtitle">
            Documents identified and organised by FormSaathi AI.
            Original document numbers and descriptions are preserved
            from the extracted instructions.
        </p>
    `;

    for (const [categoryName, documents] of Object.entries(categories)) {

        if (!Array.isArray(documents)) continue;

        html += `
            <details class="category-card">

                <summary>
                    <span>${escapeHTML(categoryName)}</span>

                    <span class="category-count">
                        ${documents.length} Documents
                    </span>
                </summary>

                <div class="category-content">
        `;

        for (const document of documents) {

            html += `
                <div class="document-entry">

                    <div class="document-number">
                        Document ${escapeHTML(document.document_number)}
                    </div>

                    <div class="document-description">
                        ${escapeHTML(document.original_text)}
                    </div>

                </div>
            `;
        }

        html += `
                </div>
            </details>
        `;
    }

    categorySection.innerHTML = html;
    categorySection.hidden = false;
}


// ============================================
// 10. DISPLAY DOCUMENT 41 STRUCTURED REQUIREMENTS
// ============================================

function displayUrgentRequirements(requirements) {

    if (!urgentSection) return;

    if (!requirements || !requirements.adults || !requirements.minors) {
        urgentSection.hidden = true;
        urgentSection.innerHTML = "";
        return;
    }

    const adults = requirements.adults;
    const minors = requirements.minors;

    function createRequirementCard(title, data) {

        const documentItems = Array.isArray(data.documents)
            ? data.documents
            : [];

        return `
            <div class="urgent-card">

                <h3>${escapeHTML(title)}</h3>

                <p class="urgent-age">
                    ${escapeHTML(data.age_condition)}
                </p>

                <div class="urgent-count">
                    Choose any ${escapeHTML(data.required_count)} documents
                </div>

                <ul>
                    ${documentItems.map(item => `
                        <li>${escapeHTML(item)}</li>
                    `).join("")}
                </ul>

            </div>
        `;
    }

    urgentSection.innerHTML = `

        <h2>Urgent Passport Application Requirements</h2>

        <p class="urgent-intro">
            Document No. 41 contains different supporting-document
            requirements based on the applicant's age.
            Review the applicable age group below.
        </p>

        <div class="urgent-grid">
            ${createRequirementCard("Adult Applicants", adults)}
            ${createRequirementCard("Minor Applicants", minors)}
        </div>

        <div class="urgent-note">
            <strong>Important note:</strong><br>
            ${escapeHTML(requirements.important_note || "")}
        </div>
    `;

    urgentSection.hidden = false;
}


// ============================================
// 11. DISPLAY EXTRACTED OCR TEXT
// ============================================

function displayExtractedText(text) {

    if (!extractedText) return;

    extractedText.textContent = text || "No text extracted.";
}


// ============================================
// 12. MAIN UPLOAD AND EXPLANATION PROCESS
// ============================================

explainButton.addEventListener("click", async function () {

    const file = fileInput.files[0];

    if (!file) {
        statusMessage.className = "err";
        statusMessage.textContent = "Please select a document first.";
        return;
    }

    const allowedExtensions = [".pdf", ".jpg", ".jpeg", ".png"];

    const extension = "." + file.name.split(".").pop().toLowerCase();

    if (!allowedExtensions.includes(extension)) {
        statusMessage.className = "err";
        statusMessage.textContent = "Please upload a PDF, JPG, JPEG or PNG file.";
        return;
    }

    if (file.size > 10 * 1024 * 1024) {
        statusMessage.className = "err";
        statusMessage.textContent = "File size must be less than 10 MB.";
        return;
    }

    const selectedLanguage = languageSelect.value;
    const uploadCard = document.querySelector(".upload-card");

    const formData = new FormData();

    formData.append("file", file);
    formData.append("language", selectedLanguage);

    explainButton.disabled = true;
    explainButton.textContent = "Scanning your document...";

    if (uploadCard) uploadCard.classList.add("busy");

    statusMessage.className = "";
    statusMessage.textContent =
        "Uploading and analysing your document. Please wait...";

    try {

        const response = await fetch("/upload-and-explain", {
            method: "POST",
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Document processing failed.");
        }

        documentName.textContent = data.original_filename;

        displayOriginalDocument(data.saved_filename);

        displayUrgentRequirements(data.urgent_application_requirements);

        displayCategories(data.categorized_documents);

        explanation.innerHTML = renderMarkdown(data.explanation);

        displayExtractedText(data.extracted_text);

        displayFormFields(data.form_fields);

        const results =
            document.getElementById("resultsSection") ||
            document.getElementById("results") ||
            document.querySelector(".results-section");

        if (results) {
            results.hidden = false;
        }

        statusMessage.className = "ok";
        statusMessage.textContent =
            "Your document has been processed successfully!";

        if (results) {
            results.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });
        }

    } catch (error) {

        console.error("FormSaathi AI Error:", error);

        statusMessage.className = "err";
        statusMessage.textContent = error.message;

    } finally {

        explainButton.disabled = false;
        explainButton.textContent = "Explain my document";

        if (uploadCard) uploadCard.classList.remove("busy");
    }

});
