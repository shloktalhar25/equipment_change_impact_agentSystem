
const API_BASE_URL = "http://127.0.0.1:8000";

const requestInput = document.getElementById("requestId");
const generateBtn = document.getElementById("generateBtn");
const downloadBtn = document.getElementById("downloadBtn");
const statusMessage = document.getElementById("statusMessage");

const reportSection = document.getElementById("reportSection");
const reportTitle = document.getElementById("reportTitle");
const summaryCards = document.getElementById("summaryCards");
const reportContent = document.getElementById("reportContent");


function setStatus(message, isError = false) {
    statusMessage.textContent = message;
    statusMessage.style.color = isError ? "#dc2626" : "#64748b";
}


function createSummaryCard(label, value) {
    const card = document.createElement("div");
    card.className = "summary-card";

    const heading = document.createElement("p");
    heading.textContent = label;

    const number = document.createElement("h3");
    number.textContent = value;

    card.append(heading, number);

    return card;
}


function renderSummary(impact) {
    summaryCards.replaceChildren();

    const metrics = [
        ["Affected Assemblies", impact.affected_assemblies.length],
        ["Affected Products", impact.affected_products.length],
        ["Affected Tests", impact.affected_tests.length],
        ["Affected Documents", impact.affected_documents.length]
    ];

    metrics.forEach(([label, value]) => {
        summaryCards.appendChild(createSummaryCard(label, value));
    });
}


function renderExplanation(explanation) {
    reportContent.replaceChildren();

    const sections = [
        ["Executive Summary", explanation.executive_summary],
        ["Change Overview", explanation.change_overview],
        ["Assembly Analysis", explanation.assembly_analysis],
        ["Product Analysis", explanation.product_analysis],
        ["Test Analysis", explanation.test_analysis],
        ["Document Analysis", explanation.document_analysis]
    ];

    sections.forEach(([heading, content]) => {
        if (!content) return;

        const section = document.createElement("section");
        section.className = "summary-card report-detail";

        const title = document.createElement("h3");
        title.textContent = heading;

        const paragraph = document.createElement("p");
        paragraph.textContent = content;

        section.append(title, paragraph);
        reportContent.appendChild(section);
    });

    if (Array.isArray(explanation.limitations)) {
        const section = document.createElement("section");
        section.className = "summary-card report-detail";

        const title = document.createElement("h3");
        title.textContent = "Limitations";

        const list = document.createElement("ul");

        explanation.limitations.forEach(item => {
            const listItem = document.createElement("li");
            listItem.textContent = item;
            list.appendChild(listItem);
        });

        section.append(title, list);
        reportContent.appendChild(section);
    }

    const review = document.createElement("section");
    review.className = "summary-card report-detail";

    const reviewTitle = document.createElement("h3");
    reviewTitle.textContent = "Engineer Review";

    const reviewStatus = document.createElement("p");
    reviewStatus.textContent = "Pending engineer review";

    review.append(reviewTitle, reviewStatus);
    reportContent.appendChild(review);
}


async function generateReport() {
    const requestId = requestInput.value.trim().toUpperCase();

    if (!requestId) {
        setStatus("Please enter a change request ID.", true);
        return;
    }

    generateBtn.disabled = true;
    downloadBtn.disabled = true;

    reportSection.classList.add("hidden");
    setStatus("Generating impact analysis and AI explanation...");

    try {
        const response = await fetch(
            `${API_BASE_URL}/api/reports/${encodeURIComponent(requestId)}`
        );

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "Report generation failed.");
        }

        reportTitle.textContent = `Impact Report — ${result.request_id}`;

        renderSummary(result.impact);
        renderExplanation(result.explanation);

        reportSection.classList.remove("hidden");

        setStatus("Impact report generated successfully.");

    } catch (error) {
        setStatus(error.message, true);

    } finally {
        generateBtn.disabled = false;
    }
}


generateBtn.addEventListener("click", generateReport);

requestInput.addEventListener("keydown", event => {
    if (event.key === "Enter") {
        generateReport();
    }
});
