
const API_BASE_URL = "http://127.0.0.1:8001";

const requestInput = document.getElementById("requestId");
const generateBtn = document.getElementById("generateBtn");
const downloadBtn = document.getElementById("downloadBtn");
const statusMessage = document.getElementById("statusMessage");

const reportSection = document.getElementById("reportSection");
const reportTitle = document.getElementById("reportTitle");
const summaryCards = document.getElementById("summaryCards");
const reportContent = document.getElementById("reportContent");
let currentRequestId = null;
let itemExplanationLookup = new Map();
let lineageCy = null;
let loadedLineageRequestId = null;
let loadedSuggestionsRequestId = null;
function setStatus(message, isError = false) {
    statusMessage.textContent = message;
    statusMessage.style.color = isError ? "#dc2626" : "#64748b";
}

function buildExplanationLookup(itemExplanations) {
    itemExplanationLookup.clear();

    const explanations = itemExplanations?.explanations || [];

    explanations.forEach(item => {
        const key = `${item.record_type}:${item.record_id}`;
        itemExplanationLookup.set(key, item);
    });
}
async function loadLineageGraph(requestId) {
    if (loadedLineageRequestId === requestId) {
        if (lineageCy) {
            lineageCy.resize();
            lineageCy.fit();
        }
        return;
    }

    const response = await fetch(
        `${API_BASE_URL}/api/reports/${encodeURIComponent(requestId)}/lineage`
    );

    if (!response.ok) {
        throw new Error("Could not load lineage graph.");
    }

    const result = await response.json();

    renderLineageSummary(result.summary);
    renderLineageGraph(result.graph);

    loadedLineageRequestId = requestId;
}

async function loadEngineeringSuggestions(requestId) {
    if (loadedSuggestionsRequestId === requestId) {
        return;
    }

    const container = document.getElementById("suggestionsContainer");

    container.textContent = "Generating engineering suggestions...";

    try {
        const response = await fetch(
            `${API_BASE_URL}/api/reports/${encodeURIComponent(requestId)}/suggestions`
        );

        if (!response.ok) {
            throw new Error("Failed to fetch engineering suggestions.");
        }

        const result = await response.json();
        console.log("Suggestions API response:", result);
        renderEngineeringSuggestions(result.suggestions || []);

        loadedSuggestionsRequestId = requestId;

    } catch (error) {
        console.error(error);
        container.textContent = "Unable to load engineering suggestions.";
    }
}

function renderEngineeringSuggestions(suggestions) {
    const container = document.getElementById("suggestionsContainer");

    container.innerHTML = "";

    suggestions.forEach((suggestion, index) => {
        const card = document.createElement("div");
        card.className = "suggestion-card";

        const priority = document.createElement("span");
        priority.className = `priority-badge ${suggestion.priority}`;
        priority.textContent = suggestion.priority.toUpperCase();

        const title = document.createElement("h3");
        title.textContent = `${index + 1}. ${suggestion.title}`;

        const action = document.createElement("p");
        action.textContent = suggestion.action;

        const reason = document.createElement("p");
        reason.textContent = suggestion.reason;

        const evidenceTitle = document.createElement("strong");
        evidenceTitle.textContent = "Related source records";

        const evidence = document.createElement("p");
        evidence.textContent =
            suggestion.related_record_ids.join(", ") || "No source records";

        card.append(priority, title, action, reason, evidenceTitle, evidence);
        container.appendChild(card);
    });
}

function renderLineageSummary(summary) {
    const container = document.getElementById("lineageSummary");

    container.innerHTML = "";

    container.appendChild(
        createSummaryCard("Graph Nodes", summary.total_nodes)
    );

    container.appendChild(
        createSummaryCard("Relationships", summary.total_edges)
    );
}
function renderLineageGraph(graph) {
    if (typeof cytoscape === "undefined") {
        throw new Error("Cytoscape library is not loaded.");
    }

    if (lineageCy) {
        lineageCy.destroy();
    }

    const elements = [
        ...graph.nodes.map(node => ({
            data: {
                ...node,
                id: node.id,
                label: node.label
            }
        })),
        ...graph.edges.map(edge => ({
            data: {
                ...edge,
                id: edge.id,
                source: edge.source,
                target: edge.target
            }
        }))
    ];
    const graphContainer = document.getElementById("lineageGraph");

    graphContainer.style.width = "100%";
    graphContainer.style.height = "650px";
    lineageCy = cytoscape({
        container: document.getElementById("lineageGraph"),
        elements,
        layout: {
            name: "breadthfirst",
            directed: true,
            padding: 40,
            spacingFactor: 1.3
        },
        style: [
            {
                selector: "node",
                style: {
                    "label": "data(label)",
                    "text-wrap": "wrap",
                    "text-max-width": 110,
                    "font-size": 11,
                    "background-color": "#64748b",
                    "color": "#1e293b",
                    "text-valign": "bottom",
                    "text-margin-y": 8,
                    "width": 42,
                    "height": 42
                }
            },
            {
                selector: 'node[type="component"]',
                style: {
                    "background-color": "#f59e0b",
                    "shape": "diamond"
                }
            },
            {
                selector: 'node[type="assembly"]',
                style: {
                    "background-color": "#3b82f6",
                    "shape": "round-rectangle"
                }
            },
            {
                selector: 'node[type="product"]',
                style: {
                    "background-color": "#16a34a",
                    "shape": "hexagon"
                }
            },
            {
                selector: "edge",
                style: {
                    "width": 2,
                    "line-color": "#94a3b8",
                    "target-arrow-color": "#94a3b8",
                    "target-arrow-shape": "triangle",
                    "curve-style": "bezier",
                    "label": "data(relationship)",
                    "font-size": 8
                }
            }
        ]
    });

    lineageCy.on("tap", "node", event => {
        renderLineageNodeDetails(event.target.data(), graph.edges);
    });
}

function renderLineageNodeDetails(node, edges) {
    const container = document.getElementById("lineageNodeDetails");

    const relatedEdges = edges.filter(
        edge => edge.source === node.id || edge.target === node.id
    );

    container.innerHTML = `
        <h3>${node.label}</h3>
        <p><strong>Type:</strong> ${node.type}</p>
        <p><strong>ID:</strong> ${node.id}</p>
        <h4>Connected relationships</h4>
        ${relatedEdges.length
            ? relatedEdges.map(edge => `
                    <p>
                        ${edge.source} → ${edge.target}
                        (${edge.relationship})
                    </p>
                    ${(edge.evidence || []).map(item =>
                `<p>Source: ${item.source_id || "N/A"}</p>`
            ).join("")
                }
                `).join("")
            : "<p>No connected relationships.</p>"
        }
    `;
}


function getItemExplanation(recordType, recordId) {
    return itemExplanationLookup.get(
        `${recordType}:${recordId}`
    );
}

function createExplanationCell(recordType, recordId) {
    const cell = document.createElement("td");
    const explanation = getItemExplanation(recordType, recordId);

    const reasonText = document.createElement("div");
    reasonText.textContent = explanation?.reason || "Explanation unavailable";
    cell.appendChild(reasonText);

    if (explanation && Array.isArray(explanation.cited_source_ids)) {
        const cited = document.createElement("div");
        cited.className = "cited-sources";
        cited.style.fontSize = "0.85em";
        cited.style.color = "#475569";
        cited.style.marginTop = "4px";
        cited.textContent = explanation.cited_source_ids.length
            ? `Cited Sources: ${explanation.cited_source_ids.join(", ")}`
            : "Cited Sources: None";
        cell.appendChild(cited);
    }

    return cell;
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
function renderAssemblyTable(assemblies) {

    const tableBody = document.getElementById("assemblyTableBody");
    const countBadge = document.getElementById("assemblyCount");

    tableBody.replaceChildren();
    countBadge.textContent = assemblies.length;

    assemblies.forEach(assembly => {

        const row = document.createElement("tr");

        // Assembly ID
        const idCell = document.createElement("td");
        idCell.textContent = assembly.assembly_id;

        // Impact Type
        const typeCell = document.createElement("td");

        const badge = document.createElement("span");
        badge.className = `impact-badge ${assembly.impact_type}`;
        badge.textContent = assembly.impact_type;

        typeCell.appendChild(badge);

        // AI Explanation
        const explanationCell = createExplanationCell(
            "assemblies",
            assembly.assembly_id
        );

        // Source Evidence
        const evidenceCell = document.createElement("td");

        const details = document.createElement("details");
        const summary = document.createElement("summary");

        summary.textContent =
            `View evidence (${(assembly.evidence || []).length})`;

        const evidenceList = document.createElement("ul");

        (assembly.evidence || []).forEach(item => {

            const listItem = document.createElement("li");

            listItem.textContent = [
                `Source: ${item.source_id}`,
                `Relationship: ${item.relationship || "direct BOM usage"}`,
                `Assembly: ${item.assembly_id || item.parent_assembly_id || "-"}`
            ].join(" | ");

            evidenceList.appendChild(listItem);
        });

        details.append(summary, evidenceList);
        evidenceCell.appendChild(details);

        row.append(
            idCell,
            typeCell,
            explanationCell,
            evidenceCell
        );

        tableBody.appendChild(row);
    });
}

function renderProductTable(products) {

    const tbody = document.getElementById("productTableBody");

    tbody.replaceChildren();

    document.getElementById("productCount").textContent =
        products.length;

    products.forEach(product => {

        const row = document.createElement("tr");

        const id = document.createElement("td");
        id.textContent = product.product_id;

        const name = document.createElement("td");
        name.textContent = product.product_name;

        const assemblies = document.createElement("td");
        assemblies.textContent =
            (product.affected_assemblies || []).join(", ");

        const explanationCell = createExplanationCell(
            "products",
            product.product_id
        );

        const evidenceCell = document.createElement("td");

        const details = document.createElement("details");
        const summary = document.createElement("summary");

        summary.textContent =
            `View evidence (${(product.evidence || []).length})`;

        const list = document.createElement("ul");

        (product.evidence || []).forEach(item => {
            const li = document.createElement("li");

            li.textContent =
                `Source: ${item.source_id} | Product: ${item.product_id}`;

            list.appendChild(li);
        });

        details.append(summary, list);
        evidenceCell.appendChild(details);

        row.append(
            id,
            name,
            assemblies,
            explanationCell,
            evidenceCell
        );

        tbody.appendChild(row);
    });
}


function renderTestTable(tests) {

    const tbody = document.getElementById("testTableBody");

    tbody.replaceChildren();

    document.getElementById("testCount").textContent =
        tests.length;

    tests.forEach(test => {

        const row = document.createElement("tr");

        const id = document.createElement("td");
        id.textContent = test.test_id;

        const name = document.createElement("td");
        name.textContent = test.name;

        const type = document.createElement("td");
        type.textContent = test.type;

        const explanationCell = createExplanationCell(
            "tests",
            test.test_id
        );

        const evidenceCell = document.createElement("td");

        const details = document.createElement("details");
        const summary = document.createElement("summary");

        summary.textContent =
            `View evidence (${(test.evidence || []).length})`;

        const list = document.createElement("ul");

        (test.evidence || []).forEach(item => {

            const li = document.createElement("li");

            li.textContent = [
                `Source: ${item.source_id}`,
                `Relationship: ${item.relationship}`,
                `Assembly: ${item.assembly_id || "-"}`,
                `Component Class: ${item.component_class || "-"}`
            ].join(" | ");

            list.appendChild(li);
        });

        details.append(summary, list);
        evidenceCell.appendChild(details);

        row.append(
            id,
            name,
            type,
            explanationCell,
            evidenceCell
        );

        tbody.appendChild(row);
    });
}


function renderDocumentTable(documents) {

    const tbody = document.getElementById("documentTableBody");

    tbody.replaceChildren();

    document.getElementById("documentCount").textContent =
        documents.length;

    documents.forEach(doc => {

        const row = document.createElement("tr");

        const id = document.createElement("td");
        id.textContent = doc.doc_id;

        const title = document.createElement("td");
        title.textContent = doc.title;

        const type = document.createElement("td");
        type.textContent = doc.type;

        const explanationCell = createExplanationCell(
            "documents",
            doc.doc_id
        );

        const evidenceCell = document.createElement("td");

        const details = document.createElement("details");
        const summary = document.createElement("summary");

        summary.textContent =
            `View evidence (${(doc.evidence || []).length})`;

        const list = document.createElement("ul");

        (doc.evidence || []).forEach(item => {

            const li = document.createElement("li");

            li.textContent = [
                `Source: ${item.source_id}`,
                `Relationship: ${item.relationship}`,
                `Assembly: ${item.assembly_id || "-"}`,
                `Component Class: ${item.component_class || "-"}`
            ].join(" | ");

            list.appendChild(li);
        });

        details.append(summary, list);
        evidenceCell.appendChild(details);

        row.append(
            id,
            title,
            type,
            explanationCell,
            evidenceCell
        );

        tbody.appendChild(row);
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
        currentRequestId = result.request_id;
        loadedSuggestionsRequestId = null;
        loadedLineageRequestId = null;
        downloadBtn.disabled = false;
        reportTitle.textContent = `Impact Report — ${result.request_id}`;

        renderSummary(result.impact);
        renderExplanation(result.explanation);
        buildExplanationLookup(result.item_explanations);
        renderAssemblyTable(result.impact.affected_assemblies);
        renderProductTable(result.impact.affected_products);
        renderTestTable(result.impact.affected_tests);
        renderDocumentTable(result.impact.affected_documents);

        reportSection.classList.remove("hidden");

        setStatus("Impact report generated successfully.");

    } catch (error) {
        setStatus(error.message, true);

    } finally {
        generateBtn.disabled = false;
    }
}

function initializeReportTabs() {

    const tabButtons = document.querySelectorAll(".tab-button");
    const tabPanels = document.querySelectorAll(".tab-panel");

    tabButtons.forEach(button => {

        button.addEventListener("click", () => {

            const targetPanelId = button.dataset.tab;

            // Update active button.
            tabButtons.forEach(tab => {
                tab.classList.remove("active");
            });

            button.classList.add("active");
            // 
            if (targetPanelId === "suggestionsTabPanel" && currentRequestId) {
                loadEngineeringSuggestions(currentRequestId);
            }
            if (targetPanelId === "approvalsTabPanel" && currentRequestId) {
                loadApprovals(currentRequestId);
            }
            // Show selected panel.
            tabPanels.forEach(panel => {
                panel.classList.add("hidden");
            });
            if (targetPanelId === "lineageTabPanel" && currentRequestId) {
                loadLineageGraph(currentRequestId).catch(error => {
                    console.error(error);
                    setStatus("Unable to load lineage graph.", true);
                });
            }
            document
                .getElementById(targetPanelId)
                .classList.remove("hidden");
        });
    });
}

generateBtn.addEventListener("click", generateReport);

requestInput.addEventListener("keydown", event => {
    if (event.key === "Enter") {
        generateReport();
    }

});
downloadBtn.addEventListener("click", () => {

    if (!currentRequestId) {
        setStatus("Generate a report before downloading.", true);
        return;
    }

    const pdfUrl =
        `${API_BASE_URL}/api/reports/${encodeURIComponent(currentRequestId)}/pdf`;

    window.location.href = pdfUrl;
});

function setApprovalStatus(message, isError = false) {
    const el = document.getElementById("approvalStatusMessage");
    if (!el) return;
    el.textContent = message;
    el.style.color = isError ? "#b91c1c" : "#0f766e";
}

async function loadApprovals(requestId) {
    try {
        const [summaryRes, historyRes, eligibleRes] = await Promise.all([
            fetch(`${API_BASE_URL}/api/reports/${encodeURIComponent(requestId)}/approvals`),
            fetch(`${API_BASE_URL}/api/reports/${encodeURIComponent(requestId)}/approvals/history`),
            fetch(`${API_BASE_URL}/api/reports/${encodeURIComponent(requestId)}/approvals/eligible`)
        ]);

        const summary = await summaryRes.json();
        const history = await historyRes.json();
        const eligible = await eligibleRes.json();

        if (!summaryRes.ok) throw new Error(summary.detail || "Failed to load approvals.");
        renderApprovalSummary(summary.counts, eligible.total_eligible);
        renderApprovalTable(requestId, summary.items);
        renderEligibleItems(eligible.eligible_items);
        renderApprovalHistory(history.history);
    } catch (error) {
        setApprovalStatus(error.message, true);
    }
}

function renderApprovalSummary(counts, eligibleCount) {
    const container = document.getElementById("approvalSummaryCards");
    container.replaceChildren(
        createSummaryCard("Pending", counts.pending),
        createSummaryCard("Approved", counts.approved),
        createSummaryCard("Rejected", counts.rejected),
        createSummaryCard("Eligible for Change Record", eligibleCount)
    );
}

function renderApprovalTable(requestId, items) {
    const tbody = document.getElementById("approvalTableBody");
    tbody.replaceChildren();

    items.forEach(item => {
        const row = document.createElement("tr");

        const itemCell = document.createElement("td");
        itemCell.textContent = item.name && item.name !== item.record_id
            ? `${item.record_id} (${item.name})`
            : item.record_id;

        const categoryCell = document.createElement("td");
        categoryCell.textContent = item.record_type;

        const evidenceCell = document.createElement("td");
        evidenceCell.textContent = (item.source_evidence_ids || []).join(", ") || "-";

        const statusCell = document.createElement("td");
        const badge = document.createElement("span");
        badge.className = `approval-badge ${item.status.toLowerCase()}`;
        badge.textContent = item.status;
        statusCell.appendChild(badge);

        const engineerCell = document.createElement("td");
        engineerCell.textContent = item.engineer_name || "-";

        const commentsCell = document.createElement("td");
        commentsCell.textContent = item.comments || "-";

        const actionCell = document.createElement("td");
        const actions = document.createElement("div");
        actions.className = "approval-actions";

        const approveBtn = document.createElement("button");
        approveBtn.className = "approve-btn";
        approveBtn.textContent = "Approve";
        approveBtn.addEventListener("click", () =>
            submitApprovalDecision(requestId, item.record_type, item.record_id, "approve")
        );

        const rejectBtn = document.createElement("button");
        rejectBtn.className = "reject-btn";
        rejectBtn.textContent = "Reject";
        rejectBtn.addEventListener("click", () =>
            submitApprovalDecision(requestId, item.record_type, item.record_id, "reject")
        );

        actions.append(approveBtn, rejectBtn);
        actionCell.appendChild(actions);

        row.append(itemCell, categoryCell, evidenceCell, statusCell, engineerCell, commentsCell, actionCell);
        tbody.appendChild(row);
    });
}

function renderEligibleItems(eligibleItems) {
    const container = document.getElementById("eligibleItemsContainer");
    container.replaceChildren();

    if (!eligibleItems.length) {
        const p = document.createElement("p");
        p.textContent = "No approved items eligible for the engineering change record yet.";
        container.appendChild(p);
        return;
    }

    const list = document.createElement("ul");
    eligibleItems.forEach(item => {
        const li = document.createElement("li");
        li.textContent = `${item.record_type}: ${item.record_id} — Approved by ${item.engineer_name}`;
        list.appendChild(li);
    });
    container.appendChild(list);
}

function renderApprovalHistory(history) {
    const tbody = document.getElementById("approvalHistoryBody");
    tbody.replaceChildren();

    history.forEach(entry => {
        const row = document.createElement("tr");
        const cells = [
            entry.history_id,
            entry.timestamp,
            entry.record_id,
            entry.record_type,
            `${entry.previous_status} → ${entry.decision}`,
            entry.engineer_name,
            entry.comments || "-"
        ];
        cells.forEach(val => {
            const td = document.createElement("td");
            td.textContent = val;
            row.appendChild(td);
        });
        tbody.appendChild(row);
    });
}

async function submitApprovalDecision(requestId, recordType, recordId, action) {
    const engineerName = document.getElementById("approvalEngineerInput").value.trim();
    const comments = document.getElementById("approvalCommentsInput").value.trim();

    if (!engineerName) {
        setApprovalStatus("Engineer name is mandatory before approving or rejecting.", true);
        return;
    }

    try {
        const response = await fetch(
            `${API_BASE_URL}/api/reports/${encodeURIComponent(requestId)}/approvals/${encodeURIComponent(recordType)}/${encodeURIComponent(recordId)}/${action}`,
            {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    engineer_name: engineerName,
                    comments: comments || null
                })
            }
        );

        const result = await response.json();
        if (!response.ok) {
            throw new Error(result.detail || "Failed to record decision.");
        }

        setApprovalStatus(`Recorded ${result.item.status} for ${recordId} by ${result.item.engineer_name}.`);
        await loadApprovals(requestId);
    } catch (error) {
        setApprovalStatus(error.message, true);
    }
}

initializeReportTabs();