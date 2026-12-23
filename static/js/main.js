/* ============================================================
   AI Hub – Main JavaScript
   ============================================================ */

document.addEventListener('DOMContentLoaded', function () {
    initThemeToggle();
    initSidebar();
    initTabs();
    initAnimations();
    initCalcForms();
});

/* ---------- Theme Toggle (Light / Dark) ---------- */
function initThemeToggle() {
    const toggle = document.getElementById('themeToggle');
    const icon = document.getElementById('themeIcon');
    if (!toggle) return;

    const saved = localStorage.getItem('aihub-theme') || 'light';
    applyTheme(saved);

    toggle.addEventListener('click', function () {
        const current = document.documentElement.getAttribute('data-theme');
        const next = current === 'dark' ? 'light' : 'dark';
        applyTheme(next);
        localStorage.setItem('aihub-theme', next);
    });

    function applyTheme(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        if (icon) {
            icon.className = theme === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
        }
        // Update Plotly charts for theme
        document.querySelectorAll('.js-plotly-plot').forEach(function (el) {
            try {
                const bgColor = theme === 'dark' ? '#1e293b' : '#ffffff';
                const fontColor = theme === 'dark' ? '#e2e8f0' : '#0f172a';
                const gridColor = theme === 'dark' ? '#334155' : '#e2e8f0';
                Plotly.relayout(el, {
                    paper_bgcolor: bgColor,
                    plot_bgcolor: bgColor,
                    font: { color: fontColor },
                    'xaxis.gridcolor': gridColor,
                    'yaxis.gridcolor': gridColor
                });
            } catch (e) { /* ignore */ }
        });
    }
}

/* ---------- Sidebar Toggle (Mobile) ---------- */
function initSidebar() {
    const toggle = document.getElementById('sidebarToggle');
    const sidebar = document.getElementById('sidebar');
    const overlay = document.getElementById('sidebarOverlay');
    if (!toggle || !sidebar) return;

    toggle.addEventListener('click', function () {
        sidebar.classList.toggle('open');
        if (overlay) overlay.classList.toggle('active');
    });

    if (overlay) {
        overlay.addEventListener('click', function () {
            sidebar.classList.remove('open');
            overlay.classList.remove('active');
        });
    }
}

/* ---------- Tab Navigation ---------- */
function initTabs() {
    document.querySelectorAll('.tab-nav-custom').forEach(function (nav) {
        nav.querySelectorAll('.tab-item').forEach(function (tab) {
            tab.addEventListener('click', function () {
                const target = this.getAttribute('data-tab');
                const container = this.closest('.tab-container') || document;

                // Deactivate all tabs in this group
                nav.querySelectorAll('.tab-item').forEach(function (t) {
                    t.classList.remove('active');
                });
                container.querySelectorAll('.tab-pane-custom').forEach(function (p) {
                    p.classList.remove('active');
                });

                // Activate selected
                this.classList.add('active');
                const pane = container.querySelector('#' + target);
                if (pane) pane.classList.add('active');
            });
        });
    });
}

/* ---------- Animations ---------- */
function initAnimations() {
    const observer = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
            if (entry.isIntersecting) {
                entry.target.classList.add('fade-in');
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.1 });

    document.querySelectorAll('.stat-card, .content-card, .quick-action-card').forEach(function (el) {
        observer.observe(el);
    });
}

/* ---------- Drag & Drop File Upload ---------- */
function initDragDrop(zoneId, inputId) {
    const zone = document.getElementById(zoneId);
    const input = document.getElementById(inputId);
    if (!zone || !input) return;

    ['dragenter', 'dragover'].forEach(function (evt) {
        zone.addEventListener(evt, function (e) {
            e.preventDefault();
            e.stopPropagation();
            zone.classList.add('dragover');
        });
    });

    ['dragleave', 'drop'].forEach(function (evt) {
        zone.addEventListener(evt, function (e) {
            e.preventDefault();
            e.stopPropagation();
            zone.classList.remove('dragover');
        });
    });

    zone.addEventListener('drop', function (e) {
        if (e.dataTransfer.files.length) {
            input.files = e.dataTransfer.files;
            updateFileName(input);
            // Auto-submit the form
            const form = zone.closest('form');
            if (form) form.submit();
        }
    });

    zone.addEventListener('click', function () {
        input.click();
    });

    input.addEventListener('change', function () {
        updateFileName(input);
    });

    function updateFileName(inp) {
        const label = zone.querySelector('.upload-zone-text');
        if (label && inp.files.length) {
            label.textContent = inp.files[0].name;
            zone.classList.add('dragover');
        }
    }
}

/* ---------- Toast Notifications ---------- */
function showToast(message, type) {
    type = type || 'info';
    const container = document.getElementById('toastContainer');
    if (!container) return;

    const icons = {
        success: 'fas fa-check-circle text-success',
        error: 'fas fa-exclamation-circle text-danger',
        warning: 'fas fa-exclamation-triangle text-warning',
        info: 'fas fa-info-circle text-primary'
    };

    const toastEl = document.createElement('div');
    toastEl.className = 'toast toast-custom show';
    toastEl.setAttribute('role', 'alert');
    toastEl.innerHTML =
        '<div class="toast-body">' +
            '<i class="' + (icons[type] || icons.info) + '"></i>' +
            '<span>' + message + '</span>' +
            '<button type="button" class="btn-close ms-auto" data-bs-dismiss="toast"></button>' +
        '</div>';

    container.appendChild(toastEl);
    setTimeout(function () {
        toastEl.classList.remove('show');
        setTimeout(function () { toastEl.remove(); }, 300);
    }, 4000);
}

/* ---------- Loading Overlay ---------- */
function toggleLoading(show) {
    const overlay = document.getElementById('loadingOverlay');
    if (!overlay) return;
    if (show) {
        overlay.classList.add('active');
    } else {
        overlay.classList.remove('active');
    }
}

/* ---------- CSRF Cookie Helper ---------- */
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

/* ---------- Plotly Chart Helper ---------- */
function renderPlotly(containerId, data, layout) {
    const theme = document.documentElement.getAttribute('data-theme');
    const bgColor = theme === 'dark' ? '#1e293b' : '#ffffff';
    const fontColor = theme === 'dark' ? '#e2e8f0' : '#0f172a';
    const gridColor = theme === 'dark' ? '#334155' : '#e2e8f0';

    const defaultLayout = {
        paper_bgcolor: bgColor,
        plot_bgcolor: bgColor,
        font: { family: 'Inter, sans-serif', color: fontColor, size: 13 },
        margin: { l: 60, r: 30, t: 50, b: 60 },
        xaxis: { gridcolor: gridColor, zerolinecolor: gridColor },
        yaxis: { gridcolor: gridColor, zerolinecolor: gridColor },
        colorway: ['#4f46e5', '#10b981', '#f59e0b', '#ef4444', '#3b82f6',
                   '#8b5cf6', '#ec4899', '#14b8a6', '#f97316', '#6366f1'],
        separators: '. ',  // decimal point, as in the forms
        hoverlabel: { font: { family: 'Inter, sans-serif' } }
    };

    // Merge layouts
    const merged = Object.assign({}, defaultLayout, layout || {});
    if (layout && layout.xaxis) {
        merged.xaxis = Object.assign({}, defaultLayout.xaxis, layout.xaxis);
    }
    if (layout && layout.yaxis) {
        merged.yaxis = Object.assign({}, defaultLayout.yaxis, layout.yaxis);
    }

    Plotly.newPlot(containerId, data, merged, {
        responsive: true,
        displayModeBar: true,
        modeBarButtonsToRemove: ['lasso2d', 'select2d'],
        displaylogo: false,
        locale: 'fr'
    });
}

/* ---------- Form Submit with Loading ---------- */
function submitWithLoading(formId) {
    const form = document.getElementById(formId);
    if (!form) return;
    toggleLoading(true);
    form.submit();
}

/* ---------- Select / Deselect All Checkboxes ---------- */
function toggleAllCheckboxes(name, checked) {
    document.querySelectorAll('input[name="' + name + '"]').forEach(function (cb) {
        cb.checked = checked;
    });
}

/* ---------- Confirm Delete ---------- */
function confirmDelete(url, itemName) {
    if (confirm('Voulez-vous vraiment supprimer « ' + itemName + ' » ? Cette action est irréversible.')) {
        const form = document.createElement('form');
        form.method = 'POST';
        form.action = url;
        const csrf = document.createElement('input');
        csrf.type = 'hidden';
        csrf.name = 'csrfmiddlewaretoken';
        csrf.value = getCookie('csrftoken');
        form.appendChild(csrf);
        document.body.appendChild(form);
        form.submit();
    }
}

/* ---------- Inferential Statistics & Linear Algebra ---------- */
function initCalcForms() {
    // Charts of the result card
    document.querySelectorAll('[data-calc-chart]').forEach(function (el) {
        const chart = JSON.parse(document.getElementById(el.dataset.calcChart).textContent);
        renderPlotly(el.id, chart.data, chart.layout);
    });

    // Show only the fields that match the selected option: data-show="field=value1|value2"
    function refresh(form) {
        form.querySelectorAll('[data-show]').forEach(function (block) {
            const rule = block.dataset.show.split('=');
            block.hidden = !rule[1].split('|').includes(form.elements[rule[0]].value);
        });
    }

    document.querySelectorAll('form.calc-form').forEach(function (form) {
        refresh(form);
        form.addEventListener('change', function () { refresh(form); });

        // Example buttons fill the form without submitting it
        form.querySelectorAll('[data-preset]').forEach(function (btn) {
            btn.addEventListener('click', function () {
                const values = JSON.parse(btn.dataset.preset);
                Object.keys(values).forEach(function (key) { form.elements[key].value = values[key]; });
                refresh(form);
            });
        });
    });
}
