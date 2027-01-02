
const API_BASE_URL = (
    window.location.hostname === "localhost" ||
    window.location.hostname === "127.0.0.1"
)
    ? "http://127.0.0.1:8001"
    : "https://impacttrace-backend.vercel.app";

const requestInput = document.getElementById("requestId");
const generateBtn = document.getElementById("generateBtn");
const downloadBtn = document.getElementById("downloadBtn");
const statusMessage = document.getElementById("statusMessage");

const reportSection = document.getElementById("reportSection");
const reportTitle = document.getElementById("reportTitle");
const summaryCards = document.getElementById("summaryCards");
const reportContent = document.getElementById("reportContent");
let currentRequestId = null;
let currentReport = null;
let itemExplanationLookup = new Map();
let lineageCy = null;
let loadedLineageRequestId = null;
let loadedSuggestionsRequestId = null;
let lineageDataCache = null;
let annotatedGraphCache = null;
let selectedLineageNodeId = null;
let collapsedBranchNodeIds = new Set();
let lineageControlsInitialized = false;
let currentSuggestions = null;
function setStatus(message, isError = false) {
    statusMessage.textContent = message;
    statusMessage.style.color = isError ? "#dc2626" : "#64748b";
}

let componentCatalog = [];

async function loadComponentCatalog() {
    try {
        const res = await fetch(`${API_BASE_URL}/api/components`);
        if (!res.ok) return;
        const data = await res.json();
        componentCatalog = data.components || [];

        const existingSel = document.getElementById("existingComponentSelect");
        const proposedSel = document.getElementById("proposedComponentSelect");
        if (!existingSel || !proposedSel) return;

        componentCatalog.forEach(c => {
            const label = `${c.component_id} (${c.part_number} · ${c.class} · ${c.supplier})`;
            const opt1 = document.createElement("option");
            opt1.value = c.component_id;
            opt1.textContent = label;
            existingSel.appendChild(opt1);

            const opt2 = document.createElement("option");
            opt2.value = c.component_id;
            opt2.textContent = label;
            proposedSel.appendChild(opt2);
        });
    } catch (_) {
        // Non-blocking if backend is offline at page load
    }
}

function updateCustomChangePreview() {
    const type = document.getElementById("customChangeType")?.value;
    const existingId = document.getElementById("existingComponentSelect")?.value;
    const proposedId = document.getElementById("proposedComponentSelect")?.value;
    const existingSup = document.getElementById("existingSupplierInput")?.value.trim();
    const proposedSup = document.getElementById("proposedSupplierInput")?.value.trim();
    const specConfirmed = document.getElementById("specUnchangedCheckbox")?.checked;
    const reason = document.getElementById("changeReasonInput")?.value.trim();
    const preview = document.getElementById("changePreviewBox");
    if (!preview) return;

    const existingComp = componentCatalog.find(c => c.component_id === existingId);
    const proposedComp = componentCatalog.find(c => c.component_id === proposedId);

    if (!existingComp) {
        preview.textContent = "Select an existing component to preview the change.";
        return;
    }

    if (type === "replace_part") {
        const before = `${existingComp.component_id} (${existingComp.part_number})`;
        const after = proposedComp ? `${proposedComp.component_id} (${proposedComp.part_number})` : "[Select proposed component]";
        preview.textContent = `Before: ${before} → After: ${after}` + (reason ? ` | Reason: ${reason}` : "");
    } else {
        const beforeSup = existingSup || existingComp.supplier || "[Existing supplier]";
        const afterSup = proposedSup || "[Proposed supplier]";
        const specText = specConfirmed ? "Spec unchanged confirmed" : "Spec confirmation required";
        preview.textContent = `Component: ${existingComp.component_id} (${existingComp.part_number}) | Supplier Before: ${beforeSup} → After: ${afterSup} | ${specText}` + (reason ? ` | Reason: ${reason}` : "");
    }
}

function initializeCustomChangeForm() {
    const typeSel = document.getElementById("customChangeType");
    const existingSel = document.getElementById("existingComponentSelect");
    const replaceFields = document.getElementById("replacePartFields");
    const supplierFields = document.getElementById("supplierChangeFields");

    if (!typeSel) return;

    const syncVisibility = () => {
        const isReplace = typeSel.value === "replace_part";
        replaceFields?.classList.toggle("hidden", !isReplace);
        supplierFields?.classList.toggle("hidden", isReplace);
        updateCustomChangePreview();
    };

    typeSel.addEventListener("change", syncVisibility);
    existingSel?.addEventListener("change", () => {
        const comp = componentCatalog.find(c => c.component_id === existingSel.value);
        const supInput = document.getElementById("existingSupplierInput");
        if (comp && supInput) supInput.value = comp.supplier || "";
        updateCustomChangePreview();
    });

    ["proposedComponentSelect", "existingSupplierInput", "proposedSupplierInput", "specUnchangedCheckbox", "changeReasonInput"]
        .forEach(id => document.getElementById(id)?.addEventListener("input", updateCustomChangePreview));

    document.getElementById("analyzeCustomBtn")?.addEventListener("click", async () => {
        const payload = {
            change_type: typeSel.value,
            existing_component_id: existingSel?.value || "",
            proposed_component_id: document.getElementById("proposedComponentSelect")?.value || null,
            existing_supplier: document.getElementById("existingSupplierInput")?.value.trim() || null,
            proposed_supplier: document.getElementById("proposedSupplierInput")?.value.trim() || null,
            spec_unchanged_confirmed: Boolean(document.getElementById("specUnchangedCheckbox")?.checked),
            change_reason: document.getElementById("changeReasonInput")?.value.trim() || ""
        };

        setStatus("Analyzing explicit change request...");
        try {
            const res = await fetch(`${API_BASE_URL}/api/reports/analyze`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload)
            });
            const result = await res.json();
            if (!res.ok) throw new Error(result.detail || "Custom change analysis failed.");

            currentRequestId = result.request_id;
            currentReport = result;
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
            setStatus("Custom impact report generated successfully.");
        } catch (err) {
            setStatus(err.message, true);
        }
    });

    syncVisibility();
    loadComponentCatalog();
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
    initializeLineageControls();

    if (loadedLineageRequestId === requestId && lineageDataCache) {
        if (lineageCy) {
            lineageCy.resize();
            lineageCy.fit(undefined, 36);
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
    lineageDataCache = result;
    annotatedGraphCache = buildAnnotatedDependencyGraph(result, currentReport);
    selectedLineageNodeId = null;
    collapsedBranchNodeIds.clear();

    populateProductBranchFilter(annotatedGraphCache);
    renderLineageNarrative(result, currentReport);
    renderLineageSummary(result);
    applyLineageFiltersAndRender();
    renderLineageRelatedPanels(null);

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

        const result = await response.json().catch(() => ({}));
        if (!response.ok) {
            throw new Error(result.detail || "Failed to fetch engineering suggestions.");
        }

        console.log("Suggestions API response:", result);
        currentSuggestions = result.suggestions || [];
        renderEngineeringSuggestions(currentSuggestions);

        loadedSuggestionsRequestId = requestId;

    } catch (error) {
        console.error(error);
        container.textContent = error.message || "Unable to load engineering suggestions.";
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

function renderLineageSummary(lineageResult) {
    const container = document.getElementById("lineageSummary");
    container.replaceChildren();

    const comp = lineageResult?.changed_component || currentReport?.impact?.changed_component || {};
    const nodes = lineageResult?.graph?.nodes || [];
    const directCount = nodes.filter(n => n.type === "assembly" && n.impact_type === "direct").length;
    const parentCount = nodes.filter(n => n.type === "assembly" && n.impact_type === "parent").length;
    const productCount = nodes.filter(n => n.type === "product").length;
    const testCount = (currentReport?.impact?.affected_tests || []).length;
    const docCount = (currentReport?.impact?.affected_documents || []).length;

    const compLabel = comp.part_number ? `${comp.component_id} (${comp.part_number})` : (comp.component_id || "-");
    const compCard = createSummaryCard("Changed Component", compLabel);
    compCard.querySelector("h3").style.fontSize = "1.1rem";

    container.append(
        compCard,
        createSummaryCard("Direct Assemblies", directCount),
        createSummaryCard("Propagated Parents", parentCount),
        createSummaryCard("Affected Products", productCount),
        createSummaryCard("Affected Tests", testCount),
        createSummaryCard("Affected Documents", docCount)
    );
}

function populateProductBranchFilter(graph) {
    const select = document.getElementById("filterProductBranch");
    if (!select) return;
    select.replaceChildren();

    const allOpt = document.createElement("option");
    allOpt.value = "all";
    allOpt.textContent = "All Product Branches";
    select.appendChild(allOpt);

    (graph?.nodes || [])
        .filter(n => n.type === "product")
        .sort((a, b) => a.id.localeCompare(b.id))
        .forEach(p => {
            const opt = document.createElement("option");
            opt.value = p.id;
            opt.textContent = `${p.id} (${p.label})`;
            select.appendChild(opt);
        });
}

function getUpstreamAncestorIds(startNodeId, edges) {
    const ancestors = new Set([startNodeId]);
    const queue = [startNodeId];
    while (queue.length) {
        const cur = queue.shift();
        edges.forEach(e => {
            if (e.target === cur && !ancestors.has(e.source)) {
                ancestors.add(e.source);
                queue.push(e.source);
            }
        });
    }
    return ancestors;
}

function renderLineageNarrative(lineageResult, report) {
    const el = document.getElementById("lineageNarrative");
    if (!el) return;
    const comp = lineageResult?.changed_component || report?.impact?.changed_component || {};
    const nodes = lineageResult?.graph?.nodes || [];
    const directCount = nodes.filter(n => n.type === "assembly" && n.impact_type === "direct").length;
    const parentCount = nodes.filter(n => n.type === "assembly" && n.impact_type === "parent").length;
    const prodCount = nodes.filter(n => n.type === "product").length;
    const testCount = (report?.impact?.affected_tests || []).length;
    const docCount = (report?.impact?.affected_documents || []).length;

    const compText = comp.part_number ? `${comp.component_id} (${comp.part_number})` : (comp.component_id || "The changed component");
    el.textContent =
        `Component ${compText} directly affects ${directCount} assembl${directCount === 1 ? "y" : "ies"} via BOM usage` +
        (parentCount ? `, propagates through ${parentCount} parent assembl${parentCount === 1 ? "y" : "ies"}` : "") +
        `, and reaches ${prodCount} finished product${prodCount === 1 ? "" : "s"}. ` +
        `${testCount} qualification test${testCount === 1 ? "" : "s"} and ${docCount} technical document${docCount === 1 ? "" : "s"} are linked for review.`;
}

function buildAnnotatedDependencyGraph(lineageResult, report) {
    const baseNodes = lineageResult?.graph?.nodes || [];
    const baseEdges = lineageResult?.graph?.edges || [];
    const approvals = report?.approvals?.items || {};
    const compId = lineageResult?.changed_component?.component_id;

    const getApprovalStatus = (cat, id) => approvals[`${cat}:${id}`]?.status || "Pending";

    const nodes = baseNodes.map(n => {
        const cat = n.type === "assembly" ? "assemblies" : n.type === "product" ? "products" : null;
        const approvalStatus = n.type === "component" ? "N/A" : getApprovalStatus(cat, n.id);
        const classification = n.type === "component"
            ? "Root"
            : (n.type === "assembly" && n.impact_type === "direct")
                ? "Direct"
                : "Propagated";
        const shortReason = n.type === "component"
            ? `Changed (${report?.change_type || "change"})`
            : n.type === "assembly"
                ? (n.impact_type === "direct" ? "Direct BOM match" : "Child assembly impact")
                : "Contains affected assembly";
        const evCount = baseEdges.filter(e => e.target === n.id && e.evidence?.source_id).length;
        return {
            ...n,
            classification,
            shortReason,
            evidenceCount: evCount,
            approvalStatus
        };
    });

    const nodeIds = new Set(nodes.map(n => n.id));
    const edges = [...baseEdges];

    (report?.impact?.affected_tests || []).forEach(t => {
        if (!nodeIds.has(t.test_id)) {
            nodeIds.add(t.test_id);
            nodes.push({
                id: t.test_id,
                type: "test",
                label: t.name || t.test_id,
                test_type: t.type,
                classification: "Propagated",
                shortReason: `${t.type} test`,
                evidenceCount: (t.evidence || []).length,
                approvalStatus: getApprovalStatus("tests", t.test_id)
            });
        }
        const targetParent = t.applies_to_assembly_id && nodeIds.has(t.applies_to_assembly_id)
            ? t.applies_to_assembly_id
            : compId;
        if (targetParent) {
            edges.push({
                id: `test:${t.test_id}:${targetParent}`,
                source: targetParent,
                target: t.test_id,
                relationship: t.applies_to_assembly_id ? "verified_by_test" : "class_test",
                evidence: (t.evidence || [])[0] || { source_id: t.test_id }
            });
        }
    });

    (report?.impact?.affected_documents || []).forEach(d => {
        if (!nodeIds.has(d.doc_id)) {
            nodeIds.add(d.doc_id);
            nodes.push({
                id: d.doc_id,
                type: "document",
                label: d.title || d.doc_id,
                doc_type: d.type,
                classification: "Propagated",
                shortReason: `${d.type} doc`,
                evidenceCount: (d.evidence || []).length,
                approvalStatus: getApprovalStatus("documents", d.doc_id)
            });
        }
        const targetParent = d.linked_assembly_id && nodeIds.has(d.linked_assembly_id)
            ? d.linked_assembly_id
            : compId;
        if (targetParent) {
            edges.push({
                id: `doc:${d.doc_id}:${targetParent}`,
                source: targetParent,
                target: d.doc_id,
                relationship: d.linked_assembly_id ? "documented_by" : "class_document",
                evidence: (d.evidence || [])[0] || { source_id: d.doc_id }
            });
        }
    });

    return { nodes, edges };
}

function getFilteredGraph(graph) {
    const showDirect = document.getElementById("filterDirect")?.checked ?? true;
    const showPropagated = document.getElementById("filterPropagated")?.checked ?? true;
    const showAssemblies = document.getElementById("filterAssemblies")?.checked ?? true;
    const showProducts = document.getElementById("filterProducts")?.checked ?? true;
    const showTestsDocs = document.getElementById("filterTestsDocs")?.checked ?? true;
    const branchProductId = document.getElementById("filterProductBranch")?.value || "all";

    let branchAllowedIds = null;
    if (branchProductId !== "all") {
        branchAllowedIds = getUpstreamAncestorIds(branchProductId, graph.edges || []);
    }

    // Collect descendants of any collapsed branch nodes
    const hiddenByCollapse = new Set();
    if (collapsedBranchNodeIds.size) {
        const adj = new Map();
        (graph.edges || []).forEach(e => {
            if (!adj.has(e.source)) adj.set(e.source, []);
            adj.get(e.source).push(e.target);
        });
        collapsedBranchNodeIds.forEach(startId => {
            const q = [...(adj.get(startId) || [])];
            while (q.length) {
                const cur = q.shift();
                if (!hiddenByCollapse.has(cur)) {
                    hiddenByCollapse.add(cur);
                    (adj.get(cur) || []).forEach(nxt => q.push(nxt));
                }
            }
        });
    }

    const visibleNodes = (graph.nodes || []).filter(node => {
        if (hiddenByCollapse.has(node.id)) return false;
        if (branchAllowedIds && !branchAllowedIds.has(node.id)) return false;
        if (node.type === "component") return true;
        if (node.type === "product") return showProducts;
        if (node.type === "test" || node.type === "document") return showTestsDocs;
        if (node.type === "assembly") {
            if (!showAssemblies) return false;
            if (node.impact_type === "direct" && !showDirect) return false;
            if (node.impact_type === "parent" && !showPropagated) return false;
            return true;
        }
        return true;
    });

    const visibleIds = new Set(visibleNodes.map(n => n.id));
    const visibleEdges = (graph.edges || []).filter(
        e => visibleIds.has(e.source) && visibleIds.has(e.target)
    );

    return { nodes: visibleNodes, edges: visibleEdges };
}

function computeLayeredPositions(nodes, edges) {
    const nodeById = new Map(nodes.map(n => [n.id, n]));
    const layerOf = new Map();

    nodes.forEach(n => {
        if (n.type === "component") layerOf.set(n.id, 0);
        else if (n.type === "assembly" && n.impact_type === "direct") layerOf.set(n.id, 1);
    });

    let maxAsmLayer = 1;
    let changed = true;
    let guard = 0;
    while (changed && guard < nodes.length + 2) {
        changed = false;
        guard += 1;
        edges.forEach(e => {
            const srcNode = nodeById.get(e.source);
            const tgtNode = nodeById.get(e.target);
            if (!srcNode || !tgtNode) return;
            if (tgtNode.type === "assembly" && tgtNode.impact_type === "parent") {
                const srcLayer = layerOf.get(e.source) ?? 1;
                const nextLayer = srcLayer + 1;
                if ((layerOf.get(e.target) ?? 0) < nextLayer) {
                    layerOf.set(e.target, nextLayer);
                    if (nextLayer > maxAsmLayer) maxAsmLayer = nextLayer;
                    changed = true;
                }
            }
        });
    }

    const productLayer = maxAsmLayer + 1;
    nodes.forEach(n => {
        if (n.type === "product") layerOf.set(n.id, productLayer);
        else if (!layerOf.has(n.id)) layerOf.set(n.id, 1);
    });

    const columns = new Map();
    nodes.forEach(n => {
        const col = layerOf.get(n.id);
        if (!columns.has(col)) columns.set(col, []);
        columns.get(col).push(n);
    });

    const positions = {};
    const xSpacing = 270;
    const ySpacing = 105;

    Array.from(columns.keys()).sort((a, b) => a - b).forEach(col => {
        const colNodes = columns.get(col).sort((a, b) => a.id.localeCompare(b.id));
        const totalHeight = (colNodes.length - 1) * ySpacing;
        colNodes.forEach((n, idx) => {
            positions[n.id] = {
                x: col * xSpacing + 120,
                y: idx * ySpacing - totalHeight / 2 + 280
            };
        });
    });

    return positions;
}

function applyLineageFiltersAndRender() {
    if (!annotatedGraphCache) return;
    const filtered = getFilteredGraph(annotatedGraphCache);
    renderLineageGraph(filtered);
}

function initializeLineageControls() {
    if (lineageControlsInitialized) return;
    lineageControlsInitialized = true;

    ["filterDirect", "filterPropagated", "filterAssemblies", "filterProducts", "filterTestsDocs", "filterProductBranch"]
        .forEach(id => {
            const el = document.getElementById(id);
            if (el) el.addEventListener("change", () => {
                selectedLineageNodeId = null;
                document.getElementById("lineageFocusBtn").disabled = true;
                document.getElementById("lineageToggleBranchBtn").disabled = true;
                applyLineageFiltersAndRender();
                renderLineageRelatedPanels(null);
            });
        });

    document.getElementById("lineageToggleBranchBtn")?.addEventListener("click", () => {
        if (!selectedLineageNodeId) return;
        if (collapsedBranchNodeIds.has(selectedLineageNodeId)) {
            collapsedBranchNodeIds.delete(selectedLineageNodeId);
        } else {
            collapsedBranchNodeIds.add(selectedLineageNodeId);
        }
        document.getElementById("lineageToggleBranchBtn").textContent =
            collapsedBranchNodeIds.has(selectedLineageNodeId) ? "Expand Branch" : "Collapse Branch";
        applyLineageFiltersAndRender();
    });

    document.getElementById("lineageFitBtn")?.addEventListener("click", () => {
        if (lineageCy) lineageCy.fit(undefined, 36);
    });
    document.getElementById("lineageZoomInBtn")?.addEventListener("click", () => {
        if (!lineageCy) return;
        const nextZoom = Math.min(2.5, lineageCy.zoom() * 1.25);
        lineageCy.zoom({
            level: nextZoom,
            renderedPosition: { x: lineageCy.width() / 2, y: lineageCy.height() / 2 }
        });
    });
    document.getElementById("lineageZoomOutBtn")?.addEventListener("click", () => {
        if (!lineageCy) return;
        const nextZoom = Math.max(0.25, lineageCy.zoom() * 0.8);
        lineageCy.zoom({
            level: nextZoom,
            renderedPosition: { x: lineageCy.width() / 2, y: lineageCy.height() / 2 }
        });
        if (nextZoom <= 0.35) {
            lineageCy.center();
        }
    });
    document.getElementById("lineageAllPathsBtn")?.addEventListener("click", () => {
        if (!lineageCy) return;
        lineageCy.elements().removeClass("dimmed highlighted");
        lineageCy.fit(undefined, 36);
    });
    document.getElementById("lineageFocusBtn")?.addEventListener("click", () => {
        if (!lineageCy || !selectedLineageNodeId) return;
        const node = lineageCy.getElementById(selectedLineageNodeId);
        if (node.length) {
            const path = node.predecessors().union(node).union(node.successors());
            lineageCy.fit(path, 50);
        }
    });
    document.getElementById("lineageResetBtn")?.addEventListener("click", () => {
        selectedLineageNodeId = null;
        document.getElementById("lineageFocusBtn").disabled = true;
        if (lineageCy) {
            lineageCy.elements().removeClass("dimmed highlighted");
            lineageCy.fit(undefined, 36);
        }
        document.getElementById("lineageEdgeInfo").textContent = "Hover or click an edge to inspect its source relationship.";
        document.getElementById("lineageNodeDetails").innerHTML =
            '<p class="muted-text">Click any node in the propagation map to inspect its details, impact path, source evidence, and linked tests/documents.</p>';
        renderLineageRelatedPanels(null);
    });
}

function renderLineageGraph(graph) {
    if (typeof cytoscape === "undefined") {
        throw new Error("Cytoscape library is not loaded.");
    }

    if (lineageCy) {
        lineageCy.destroy();
    }

    const positions = computeLayeredPositions(graph.nodes, graph.edges);

    const elements = [
        ...graph.nodes.map(node => ({
            data: {
                ...node,
                id: node.id,
                displayLabel: `${node.id} · ${node.label}\n${node.type.toUpperCase()} (${node.classification})\n${node.shortReason} | Ev:${node.evidenceCount} | ${node.approvalStatus}`
            },
            position: positions[node.id]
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

    const useDagre = typeof cytoscapeDagre !== "undefined" && typeof dagre !== "undefined";
    if (useDagre && typeof cytoscape.use === "function") {
        try { cytoscape.use(cytoscapeDagre); } catch (_) { /* already registered */ }
    }

    lineageCy = cytoscape({
        container: document.getElementById("lineageGraph"),
        elements,
        autoungrabify: true,
        minZoom: 0.25,
        maxZoom: 2.5,
        wheelSensitivity: 0.25,
        layout: useDagre
            ? { name: "dagre", rankDir: "LR", nodeSep: 28, rankSep: 90, padding: 30 }
            : { name: "preset", padding: 36 },
        style: [
            {
                selector: "node",
                style: {
                    "label": "data(displayLabel)",
                    "text-wrap": "wrap",
                    "text-max-width": 170,
                    "font-size": 10,
                    "font-weight": 600,
                    "shape": "round-rectangle",
                    "background-color": "#64748b",
                    "color": "#ffffff",
                    "text-valign": "center",
                    "text-halign": "center",
                    "width": 185,
                    "height": 64,
                    "padding": "6px",
                    "border-width": 2,
                    "border-color": "#ffffff"
                }
            },
            {
                selector: 'node[type="component"]',
                style: { "background-color": "#ea580c" }
            },
            {
                selector: 'node[type="assembly"][impact_type="direct"]',
                style: { "background-color": "#2563eb" }
            },
            {
                selector: 'node[type="assembly"][impact_type="parent"]',
                style: { "background-color": "#7c3aed" }
            },
            {
                selector: 'node[type="product"]',
                style: { "background-color": "#16a34a" }
            },
            {
                selector: 'node[type="test"]',
                style: { "background-color": "#0d9488" }
            },
            {
                selector: 'node[type="document"]',
                style: { "background-color": "#d97706" }
            },
            {
                selector: "edge",
                style: {
                    "width": 2,
                    "line-color": "#94a3b8",
                    "target-arrow-color": "#94a3b8",
                    "target-arrow-shape": "triangle",
                    "curve-style": "taxi",
                    "taxi-direction": "rightward",
                    "arrow-scale": 1.1
                }
            },
            {
                selector: ".dimmed",
                style: {
                    "opacity": 0.18
                }
            },
            {
                selector: "node.highlighted",
                style: {
                    "border-width": 3,
                    "border-color": "#0f172a",
                    "opacity": 1
                }
            },
            {
                selector: "edge.highlighted",
                style: {
                    "width": 3,
                    "line-color": "#0f172a",
                    "target-arrow-color": "#0f172a",
                    "opacity": 1
                }
            }
        ]
    });

    lineageCy.on("tap", "node", event => {
        const cyNode = event.target;
        selectedLineageNodeId = cyNode.id();
        document.getElementById("lineageFocusBtn").disabled = false;
        const toggleBtn = document.getElementById("lineageToggleBranchBtn");
        toggleBtn.disabled = false;
        toggleBtn.textContent = collapsedBranchNodeIds.has(selectedLineageNodeId) ? "Expand Branch" : "Collapse Branch";

        const pathElements = cyNode.predecessors().union(cyNode).union(cyNode.successors());
        lineageCy.elements().addClass("dimmed").removeClass("highlighted");
        pathElements.removeClass("dimmed").addClass("highlighted");

        renderLineageNodeDetails(cyNode.data(), annotatedGraphCache || lineageDataCache.graph);
        renderLineageRelatedPanels(cyNode.data());
    });

    const showEdgeDetails = event => {
        const edge = event.target.data();
        const ev = edge.evidence || {};
        const srcText = ev.source_id ? ` | Source: ${ev.source_id}` : "";
        document.getElementById("lineageEdgeInfo").textContent =
            `${edge.source} → ${edge.target} (${edge.relationship.replaceAll("_", " ")}${srcText})`;
    };

    lineageCy.on("mouseover", "edge", showEdgeDetails);
    lineageCy.on("tap", "edge", showEdgeDetails);
}

function findReadablePathsToNode(targetNodeId, graph) {
    const nodesById = new Map((graph.nodes || []).map(n => [n.id, n]));
    const compNode = (graph.nodes || []).find(n => n.type === "component");
    if (!compNode) return [];
    if (compNode.id === targetNodeId) {
        return [`${compNode.id} (${compNode.label})`];
    }

    const adj = new Map();
    (graph.edges || []).forEach(e => {
        if (!adj.has(e.source)) adj.set(e.source, []);
        adj.get(e.source).push(e.target);
    });

    const paths = [];
    const dfs = (cur, trail) => {
        if (paths.length >= 6) return;
        if (cur === targetNodeId) {
            paths.push(
                trail.map(id => {
                    const n = nodesById.get(id);
                    return n ? `${n.id} (${n.label})` : id;
                }).join(" → ")
            );
            return;
        }
        for (const nxt of adj.get(cur) || []) {
            if (!trail.includes(nxt)) {
                dfs(nxt, [...trail, nxt]);
            }
        }
    };
    dfs(compNode.id, [compNode.id]);
    return paths;
}

function getRelatedTestsAndDocs(nodeData) {
    const tests = currentReport?.impact?.affected_tests || [];
    const docs = currentReport?.impact?.affected_documents || [];
    if (!nodeData) return { tests, docs };

    if (nodeData.type === "component") {
        const cls = nodeData.component_class;
        return {
            tests: tests.filter(t => t.applies_to_component_class === cls),
            docs: docs.filter(d => d.linked_component_class === cls)
        };
    }
    if (nodeData.type === "assembly") {
        return {
            tests: tests.filter(t => t.applies_to_assembly_id === nodeData.id),
            docs: docs.filter(d => d.linked_assembly_id === nodeData.id)
        };
    }
    if (nodeData.type === "product") {
        const prod = (currentReport?.impact?.affected_products || []).find(p => p.product_id === nodeData.id);
        const asmSet = new Set(prod?.affected_assemblies || []);
        return {
            tests: tests.filter(t => asmSet.has(t.applies_to_assembly_id)),
            docs: docs.filter(d => asmSet.has(d.linked_assembly_id))
        };
    }
    return { tests: [], docs: [] };
}

function renderLineageRelatedPanels(nodeData) {
    const { tests, docs } = getRelatedTestsAndDocs(nodeData);
    const testsPanel = document.getElementById("lineageTestsPanel");
    const docsPanel = document.getElementById("lineageDocsPanel");
    document.getElementById("lineageTestCount").textContent = tests.length;
    document.getElementById("lineageDocCount").textContent = docs.length;

    testsPanel.replaceChildren();
    if (!tests.length) {
        const p = document.createElement("p");
        p.textContent = "No linked tests for the current selection.";
        testsPanel.appendChild(p);
    } else {
        tests.forEach(t => {
            const div = document.createElement("div");
            div.className = "lineage-list-item";
            const target = t.applies_to_assembly_id || t.applies_to_component_class || "-";
            div.textContent = `${t.test_id} (${t.name}) — ${t.type} [Target: ${target}]`;
            testsPanel.appendChild(div);
        });
    }

    docsPanel.replaceChildren();
    if (!docs.length) {
        const p = document.createElement("p");
        p.textContent = "No linked documents for the current selection.";
        docsPanel.appendChild(p);
    } else {
        docs.forEach(d => {
            const div = document.createElement("div");
            div.className = "lineage-list-item";
            const target = d.linked_assembly_id || d.linked_component_class || "-";
            div.textContent = `${d.doc_id} (${d.title}) — ${d.type} [Linked: ${target}]`;
            docsPanel.appendChild(div);
        });
    }
}

function renderLineageNodeDetails(node, graph) {
    const container = document.getElementById("lineageNodeDetails");
    container.replaceChildren();

    const edges = graph?.edges || [];
    const upstream = edges.filter(e => e.target === node.id);
    const downstream = edges.filter(e => e.source === node.id);
    const classification =
        node.type === "component"
            ? "Root Changed Component"
            : node.type === "assembly"
                ? (node.impact_type === "direct" ? "Direct Impact" : "Propagated Impact")
                : "Propagated Impact (Product)";

    const expCategory = node.type === "assembly"
        ? "assemblies"
        : node.type === "product"
            ? "products"
            : node.type === "test"
                ? "tests"
                : node.type === "document"
                    ? "documents"
                    : null;
    const aiExp = expCategory ? getItemExplanation(expCategory, node.id) : null;
    const paths = findReadablePathsToNode(node.id, graph);
    const { tests, docs } = getRelatedTestsAndDocs(node);
    const approvalItem = expCategory ? currentReport?.approvals?.items?.[`${expCategory}:${node.id}`] : null;
    const approvalHistory = (currentReport?.approvals?.history || []).filter(
        h => h.record_type === expCategory && h.record_id === node.id
    );
    const relatedSuggestions = (currentSuggestions || currentReport?.engineering_suggestions?.suggestions || []).filter(
        s => Array.isArray(s.related_record_ids) && s.related_record_ids.includes(node.id)
    );

    const evidenceIds = new Set(aiExp?.cited_source_ids || []);
    [...upstream, ...downstream].forEach(e => {
        if (e.evidence?.source_id) evidenceIds.add(e.evidence.source_id);
    });

    const title = document.createElement("h3");
    title.textContent = `${node.id} — ${node.label}`;

    const meta = document.createElement("p");
    meta.innerHTML = `<strong>Type:</strong> ${node.type} &nbsp;|&nbsp; <strong>Classification:</strong> ${classification}`;

    container.append(title, meta);

    if (aiExp?.reason) {
        const whyH = document.createElement("h4");
        whyH.textContent = "Why Affected";
        const whyP = document.createElement("p");
        whyP.textContent = aiExp.reason;
        container.append(whyH, whyP);
    }

    if (paths.length) {
        const pathH = document.createElement("h4");
        pathH.textContent = "Impact Propagation Path";
        container.appendChild(pathH);
        paths.forEach(pStr => {
            const box = document.createElement("div");
            box.className = "lineage-path-box";
            box.textContent = pStr;
            container.appendChild(box);
        });
    }

    const relH = document.createElement("h4");
    relH.textContent = "Parent / Child Relationships";
    const relList = document.createElement("ul");
    if (!upstream.length && !downstream.length) {
        const li = document.createElement("li");
        li.textContent = "No connected relationships in current filter.";
        relList.appendChild(li);
    } else {
        upstream.forEach(e => {
            const li = document.createElement("li");
            li.textContent = `Upstream: ${e.source} → ${e.target} (${e.relationship})`;
            relList.appendChild(li);
        });
        downstream.forEach(e => {
            const li = document.createElement("li");
            li.textContent = `Downstream: ${e.source} → ${e.target} (${e.relationship})`;
            relList.appendChild(li);
        });
    }
    container.append(relH, relList);

    const evH = document.createElement("h4");
    evH.textContent = "Source Evidence IDs";
    const evP = document.createElement("p");
    evP.textContent = evidenceIds.size ? Array.from(evidenceIds).join(", ") : "None";
    container.append(evH, evP);

    const tdH = document.createElement("h4");
    tdH.textContent = `Related Tests (${tests.length}) & Documents (${docs.length})`;
    const tdP = document.createElement("p");
    const tText = tests.slice(0, 4).map(t => t.test_id).join(", ") || "None";
    const dText = docs.slice(0, 4).map(d => d.doc_id).join(", ") || "None";
    tdP.textContent = `Tests: ${tText}${tests.length > 4 ? " ..." : ""} | Documents: ${dText}${docs.length > 4 ? " ..." : ""}`;
    container.append(tdH, tdP);

    if (relatedSuggestions.length) {
        const sugH = document.createElement("h4");
        sugH.textContent = "AI Engineering Suggestions (Advisory Only — Not Approval)";
        container.appendChild(sugH);
        relatedSuggestions.forEach(s => {
            const box = document.createElement("div");
            box.className = "advisory-note";
            box.textContent = `[${(s.priority || "medium").toUpperCase()}] ${s.title}: ${s.action}`;
            container.appendChild(box);
        });
    }

    if (approvalItem) {
        const appH = document.createElement("h4");
        appH.textContent = "Engineer Approval";
        const appP = document.createElement("p");
        appP.textContent = `Status: ${approvalItem.status}` +
            (approvalItem.engineer_name ? ` | Engineer: ${approvalItem.engineer_name}` : "") +
            (approvalItem.comments ? ` | Comments: ${approvalItem.comments}` : "");
        container.append(appH, appP);

        if (approvalHistory.length) {
            const histList = document.createElement("ul");
            approvalHistory.forEach(h => {
                const li = document.createElement("li");
                li.textContent = `${h.previous_status} → ${h.decision} by ${h.engineer_name} (${h.timestamp})`;
                histList.appendChild(li);
            });
            container.appendChild(histList);
        }
    }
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
        currentReport = result;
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

document.getElementById("downloadApprovalsPdfBtn")?.addEventListener("click", () => {
    if (!currentRequestId) {
        setApprovalStatus("Generate a report before downloading.", true);
        return;
    }
    window.location.href =
        `${API_BASE_URL}/api/reports/${encodeURIComponent(currentRequestId)}/approvals/pdf`;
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
initializeCustomChangeForm();