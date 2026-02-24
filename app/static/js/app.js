// DOM Elements
const elements = {
    input: document.getElementById('fix-input'),
    fileUpload: document.getElementById('file-upload'),
    fileName: document.getElementById('file-name'),
    btnParse: document.getElementById('btn-parse'),
    btnClear: document.getElementById('btn-clear'),
    btnSample: document.getElementById('btn-sample'),
    timelineBody: document.getElementById('timeline-body'),
    detailBody: document.getElementById('detail-body'),
    messageCount: document.getElementById('message-count'),
    skipCommon: document.getElementById('skip-common'),
    toast: document.getElementById('toast'),
    toastMessage: document.getElementById('toast-message'),
    loading: document.getElementById('loading'),
    // AI Panel Elements
    aiPanel: document.getElementById('ai-panel'),
    aiProviderBadge: document.getElementById('ai-provider-badge'),
    analysisType: document.getElementById('analysis-type'),
    btnAnalyze: document.getElementById('btn-analyze'),
    anomalyContainer: document.getElementById('anomaly-container'),
    anomalyList: document.getElementById('anomaly-list'),
    aiOutput: document.getElementById('ai-output')
};

// State
let parsedData = [];
let selectedMessageIndex = null;
const COMMON_TAGS = [8, 9, 10]; // BeginString, BodyLength, CheckSum

// Event Listeners
document.addEventListener('DOMContentLoaded', () => {
    elements.btnParse.addEventListener('click', handleParseText);
    elements.btnClear.addEventListener('click', clearAll);
    elements.btnSample.addEventListener('click', loadSample);
    elements.fileUpload.addEventListener('change', handleFileUpload);
    elements.btnAnalyze.addEventListener('click', handleAnalyze);
    elements.skipCommon.addEventListener('change', () => {
        if (selectedMessageIndex !== null) {
            renderDetail(parsedData[selectedMessageIndex]);
        }
    });

    // Fetch AI config on load
    fetchAIConfig();

    // Keyboard navigation
    document.addEventListener('keydown', (e) => {
        if (parsedData.length === 0 || selectedMessageIndex === null) return;

        // Don't interfere if user is typing in the textarea
        if (document.activeElement === elements.input) return;

        if (e.key === 'ArrowDown') {
            e.preventDefault();
            if (selectedMessageIndex < parsedData.length - 1) {
                selectMessage(selectedMessageIndex + 1);
            }
        } else if (e.key === 'ArrowUp') {
            e.preventDefault();
            if (selectedMessageIndex > 0) {
                selectMessage(selectedMessageIndex - 1);
            }
        }
    });
});

// Actions
async function handleParseText() {
    const text = elements.input.value.trim();
    if (!text) {
        showToast('Please enter FIX messages first.', true);
        return;
    }

    showLoading(true);
    try {
        const response = await fetch('/api/parse', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ raw_text: text })
        });

        await handleApiResponse(response);
    } catch (error) {
        showToast(error.message || 'Failed to connect to parser API', true);
    } finally {
        showLoading(false);
    }
}

async function handleFileUpload(event) {
    const file = event.target.files[0];
    if (!file) return;

    elements.fileName.textContent = file.name;
    elements.input.value = ''; // clear text area if they upload file

    const formData = new FormData();
    formData.append('file', file);

    showLoading(true);
    try {
        const response = await fetch('/api/parse-file', {
            method: 'POST',
            body: formData
        });

        await handleApiResponse(response);
    } catch (error) {
        showToast(error.message || 'Failed to upload file', true);
    } finally {
        showLoading(false);
        // Reset file input so they can upload same file again if needed
        elements.fileUpload.value = '';
    }
}

async function handleApiResponse(response) {
    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.detail || 'Parse failed');
    }

    parsedData = data.messages || [];
    elements.messageCount.textContent = `${data.message_count} message${data.message_count !== 1 ? 's' : ''}`;

    elements.timelineBody.innerHTML = ''; // Clear empty row
    renderTimeline(parsedData);

    // Show AI panel
    elements.aiPanel.classList.remove('hidden');

    // Auto-select first row if available
    if (parsedData.length > 0) {
        selectMessage(0);
    }

    showToast('Successfully parsed messages');
}

function loadSample() {
    const sample = "8=FIX.4.2|9=178|35=D|49=CLIENT1|56=BROKER|34=101|52=20231024-10:15:30.123|11=ORD-99881|54=1|38=100|55=AAPL|40=2|44=175.50|59=0|10=123|\n8=FIX.4.2|9=154|35=8|49=BROKER|56=CLIENT1|34=102|52=20231024-10:15:30.200|11=ORD-99881|37=EXEC-1002|39=0|150=0|54=1|38=100|55=AAPL|151=100|14=0|10=045|\n8=FIX.4.2|9=162|35=8|49=BROKER|56=CLIENT1|34=103|52=20231024-10:15:31.500|11=ORD-99881|37=EXEC-1002|39=2|150=2|54=1|38=100|55=AAPL|151=0|14=100|31=175.50|32=100|10=222|\n8=FIX.4.2|9=112|35=9|49=BROKER|56=CLIENT1|34=104|52=20231024-10:15:32.100|11=ORD-99881|39=8|41=ORD-99881|58=Invalid Price|10=011|";

    elements.input.value = sample;
    elements.fileName.textContent = '';
}

function clearAll() {
    elements.input.value = '';
    elements.fileUpload.value = '';
    elements.fileName.textContent = '';
    parsedData = [];
    selectedMessageIndex = null;
    elements.messageCount.textContent = '0 messages';

    elements.timelineBody.innerHTML = '<tr class="empty-row"><td colspan="6">No data. Paste text or upload a file to begin.</td></tr>';
    elements.detailBody.innerHTML = '<tr class="empty-row"><td colspan="4">Select a message from the timeline to view details.</td></tr>';

    // Hide and clear AI panel
    elements.aiPanel.classList.add('hidden');
    elements.anomalyContainer.classList.add('hidden');
    elements.anomalyList.innerHTML = '';
    elements.aiOutput.textContent = "Click 'Analyse' to get deep insights into this FIX session.";
}

// AI Functions
async function fetchAIConfig() {
    try {
        const response = await fetch('/api/config');
        if (response.ok) {
            const config = await response.json();
            if (config.configured) {
                elements.aiProviderBadge.textContent = `${config.provider} / ${config.model}`;
                elements.aiProviderBadge.style.opacity = '1';
                elements.btnAnalyze.disabled = false;
            } else {
                elements.aiProviderBadge.textContent = 'AI Not Configured';
                elements.aiProviderBadge.classList.add('badge-reject');
                elements.btnAnalyze.disabled = true;
                elements.aiOutput.textContent = 'Please configure an AI_API_KEY in the .env file to enable analysis.';
            }
        }
    } catch (e) {
        elements.aiProviderBadge.textContent = 'Config Error';
    }
}

async function handleAnalyze() {
    if (parsedData.length === 0) return;

    const type = elements.analysisType.value;
    elements.aiOutput.innerHTML = '<span class="streaming-cursor"></span>';
    elements.anomalyContainer.classList.add('hidden');
    elements.anomalyList.innerHTML = '';
    elements.btnAnalyze.disabled = true;

    try {
        const response = await fetch('/api/analyze/stream', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                messages: parsedData,
                analysis_type: type
            })
        });

        if (!response.ok) throw new Error('Analysis stream failed');

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let fullText = '';
        let hasReadMetadata = false;

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            const chunk = decoder.decode(value, { stream: true });

            let processedChunk = chunk;
            if (!hasReadMetadata && chunk.includes('[METADATA]')) {
                const parts = chunk.split('[METADATA]');
                const metaParts = parts[1].split('\n\n');
                const metadataRaw = metaParts[0];

                try {
                    const metadata = JSON.parse(metadataRaw);
                    renderAIAnomalies(metadata.anomalies);
                } catch (e) { console.error("Metadata parse error", e); }

                processedChunk = metaParts.slice(1).join('\n\n');
                hasReadMetadata = true;
            }

            fullText += processedChunk;
            elements.aiOutput.innerHTML = formatAIOutput(fullText) + '<span class="streaming-cursor"></span>';
        }

        elements.aiOutput.innerHTML = formatAIOutput(fullText);

    } catch (error) {
        showToast('AI Analysis failed: ' + error.message, true);
        elements.aiOutput.textContent = 'Error: ' + error.message;
    } finally {
        elements.btnAnalyze.disabled = false;
    }
}

function renderAIAnomalies(anomalies) {
    if (!anomalies || anomalies.length === 0) {
        elements.anomalyContainer.classList.add('hidden');
        return;
    }

    elements.anomalyContainer.classList.remove('hidden');
    elements.anomalyList.innerHTML = '';

    anomalies.forEach(a => {
        const severityClass = `severity-${a.severity}`;
        const icon = a.severity === 'error' ? '❌' : (a.severity === 'warning' ? '⚠' : 'ℹ');

        const div = document.createElement('div');
        div.className = 'anomaly-item';
        div.innerHTML = `<span class="${severityClass}">${icon} Msg #${a.message_index}:</span> ${a.description}`;
        elements.anomalyList.appendChild(div);
    });
}

function formatAIOutput(text) {
    // Simple markdown-ish formatting for bold text **word**
    return text
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/^- (.*)/gm, '&bull; $1');
}

// Rendering
function renderTimeline(messages) {
    if (messages.length === 0) {
        elements.timelineBody.innerHTML = '<tr class="empty-row"><td colspan="6">No data available.</td></tr>';
        return;
    }

    elements.timelineBody.innerHTML = '';

    messages.forEach((msg, index) => {
        const tr = document.createElement('tr');
        tr.dataset.index = index;

        let typeClass = 'badge-admin';
        if (msg.msg_type === 'D') typeClass = 'badge-new';
        else if (msg.msg_type === '8') typeClass = 'badge-exec';
        else if (msg.msg_type === 'G' || msg.msg_type === 'F') typeClass = 'badge-cancel';
        else if (msg.msg_type === '3' || msg.msg_type === '9') typeClass = 'badge-reject';

        const summary = msg.client_order_id ? `ClOrdID: ${msg.client_order_id}` : '';

        tr.innerHTML = `
            <td>${msg.message_index}</td>
            <td>${msg.timestamp ? msg.timestamp.split('-')[1] || msg.timestamp : '--'}</td>
            <td>${msg.sender || '--'}</td>
            <td>${msg.target || '--'}</td>
            <td><span class="badge ${typeClass}">${msg.msg_type_description || msg.msg_type || '--'}</span></td>
            <td>${summary}</td>
        `;

        tr.addEventListener('click', () => selectMessage(index));
        elements.timelineBody.appendChild(tr);
    });
}

function renderDetail(message) {
    if (!message) return;

    const skipCommon = elements.skipCommon.checked;
    elements.detailBody.innerHTML = '';

    const fieldsToRender = skipCommon
        ? message.fields.filter(f => !COMMON_TAGS.includes(f.tag))
        : message.fields;

    fieldsToRender.forEach(field => {
        const tr = document.createElement('tr');

        // Style row based on header/trailer status
        if (field.tag === 8 || field.tag === 9 || field.tag === 35 || field.tag === 49 || field.tag === 56 || field.tag === 34 || field.tag === 52) {
            tr.className = 'row-header';
        } else if (field.tag === 10) {
            tr.className = 'row-trailer';
        }

        tr.innerHTML = `
            <td>${field.tag}</td>
            <td>${field.tag_description || '<em>Unknown</em>'}</td>
            <td class="field-value">${field.value}</td>
            <td>${field.value_description || ''}</td>
        `;
        elements.detailBody.appendChild(tr);
    });
}

function selectMessage(index) {
    selectedMessageIndex = index;

    // Update active row highlighting
    const rows = elements.timelineBody.querySelectorAll('tr');
    rows.forEach(r => r.classList.remove('selected'));

    const selectedRow = elements.timelineBody.querySelector(`tr[data-index="${index}"]`);
    if (selectedRow) {
        selectedRow.classList.add('selected');
        selectedRow.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }

    renderDetail(parsedData[index]);
}

// UI Helpers
function showToast(message, isError = false) {
    elements.toastMessage.textContent = message;

    if (isError) {
        elements.toast.classList.add('error');
    } else {
        elements.toast.classList.remove('error');
    }

    elements.toast.classList.remove('hidden');

    setTimeout(() => {
        elements.toast.classList.add('hidden');
    }, 4000);
}

function showLoading(show) {
    if (show) {
        elements.loading.classList.remove('hidden');
    } else {
        elements.loading.classList.add('hidden');
    }
}