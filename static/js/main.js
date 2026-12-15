document.addEventListener('DOMContentLoaded', function() {
    initSidebar();
    initTooltips();
    initConfirmDelete();
    initAutoDismissAlerts();
    initTableSorting();
    initDynamicCatchmentTankSelects();
});

function initSidebar() {
    const sidebar = document.getElementById('sidebar');
    const toggleBtn = document.getElementById('sidebar-toggle');
    const mainContent = document.getElementById('main-content');
    
    if (!sidebar || !toggleBtn) return;
    
    let overlay = document.createElement('div');
    overlay.className = 'sidebar-overlay';
    document.body.appendChild(overlay);
    
    toggleBtn.addEventListener('click', function() {
        sidebar.classList.toggle('show');
        overlay.classList.toggle('show');
    });
    
    overlay.addEventListener('click', function() {
        sidebar.classList.remove('show');
        overlay.classList.remove('show');
    });
    
    document.addEventListener('click', function(e) {
        if (window.innerWidth < 992 && 
            !sidebar.contains(e.target) && 
            !toggleBtn.contains(e.target) &&
            sidebar.classList.contains('show')) {
            sidebar.classList.remove('show');
            overlay.classList.remove('show');
        }
    });
    
    window.addEventListener('resize', function() {
        if (window.innerWidth >= 992) {
            sidebar.classList.remove('show');
            overlay.classList.remove('show');
        }
    });
}

function initTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function(tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

function initConfirmDelete() {
    document.querySelectorAll('form[data-confirm-delete]').forEach(form => {
        form.addEventListener('submit', function(e) {
            const message = this.dataset.confirmDelete || 'Are you sure you want to delete this item?';
            if (!confirm(message)) {
                e.preventDefault();
            }
        });
    });
    
    document.querySelectorAll('a[data-confirm-delete]').forEach(link => {
        link.addEventListener('click', function(e) {
            const message = this.dataset.confirmDelete || 'Are you sure you want to delete this item?';
            if (!confirm(message)) {
                e.preventDefault();
            }
        });
    });
}

function initAutoDismissAlerts() {
    document.querySelectorAll('.alert-dismissible:not(.flash-messages .alert)').forEach(alert => {
        setTimeout(() => {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });
}

function initTableSorting() {
    document.querySelectorAll('th[data-sort]').forEach(th => {
        th.style.cursor = 'pointer';
        th.addEventListener('click', function() {
            const table = this.closest('table');
            const sortField = this.dataset.sort;
            const currentOrder = this.dataset.order || 'asc';
            const newOrder = currentOrder === 'asc' ? 'desc' : 'asc';
            
            const url = new URL(window.location.href);
            url.searchParams.set('sort', sortField);
            url.searchParams.set('order', newOrder);
            url.searchParams.delete('page');
            
            window.location.href = url.toString();
        });
        
        const urlParams = new URLSearchParams(window.location.search);
        if (urlParams.get('sort') === th.dataset.sort) {
            const order = urlParams.get('order') || 'asc';
            th.dataset.order = order;
            th.innerHTML += order === 'asc' ? ' <i class="bi bi-sort-up"></i>' : ' <i class="bi bi-sort-down"></i>';
        }
    });
}

function initDynamicCatchmentTankSelects() {
    const buildingSelect = document.getElementById('building_id');
    const catchmentSelect = document.getElementById('catchment_id');
    const tankSelect = document.getElementById('tank_id');
    
    if (!buildingSelect) return;
    
    buildingSelect.addEventListener('change', function() {
        const buildingId = this.value;
        
        if (catchmentSelect) {
            catchmentSelect.innerHTML = '<option value="">Loading...</option>';
            catchmentSelect.disabled = true;
            
            fetch(`/installations/api/catchments/${buildingId}`)
                .then(response => response.json())
                .then(data => {
                    catchmentSelect.innerHTML = '<option value="">Select catchment area</option>';
                    data.catchments.forEach(c => {
                        const option = document.createElement('option');
                        option.value = c.catchment_id;
                        option.textContent = `${c.surface_type} - ${c.area_sqm} sqm (coeff: ${c.runoff_coefficient})`;
                        catchmentSelect.appendChild(option);
                    });
                    catchmentSelect.disabled = false;
                })
                .catch(() => {
                    catchmentSelect.innerHTML = '<option value="">Error loading</option>';
                    catchmentSelect.disabled = false;
                });
        }
        
        if (tankSelect) {
            tankSelect.innerHTML = '<option value="">Loading...</option>';
            tankSelect.disabled = true;
            
            fetch(`/installations/api/tanks/${buildingId}`)
                .then(response => response.json())
                .then(data => {
                    tankSelect.innerHTML = '<option value="">Select tank</option>';
                    data.tanks.forEach(t => {
                        const option = document.createElement('option');
                        option.value = t.tank_id;
                        option.textContent = `${t.tank_type} - ${t.capacity_litres.toLocaleString()}L (${t.material})`;
                        tankSelect.appendChild(option);
                    });
                    tankSelect.disabled = false;
                })
                .catch(() => {
                    tankSelect.innerHTML = '<option value="">Error loading</option>';
                    tankSelect.disabled = false;
                });
        }
    });
}

function formatNumber(num) {
    if (num >= 1000000) {
        return (num / 1000000).toFixed(1) + 'M';
    }
    if (num >= 1000) {
        return (num / 1000).toFixed(1) + 'K';
    }
    return num.toLocaleString();
}

function showToast(message, type = 'info') {
    const toastContainer = document.getElementById('toast-container') || createToastContainer();
    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-white bg-${type} border-0`;
    toast.setAttribute('role', 'alert');
    toast.setAttribute('aria-live', 'assertive');
    toast.setAttribute('aria-atomic', 'true');
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">${message}</div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;
    toastContainer.appendChild(toast);
    const bsToast = new bootstrap.Toast(toast, { delay: 3000 });
    bsToast.show();
    toast.addEventListener('hidden.bs.toast', () => toast.remove());
}

function createToastContainer() {
    const container = document.createElement('div');
    container.id = 'toast-container';
    container.className = 'toast-container position-fixed bottom-0 end-0 p-3';
    container.style.zIndex = '1100';
    document.body.appendChild(container);
    return container;
}

function validateForm(formId) {
    const form = document.getElementById(formId);
    if (!form) return true;
    
    let isValid = true;
    const requiredFields = form.querySelectorAll('[required]');
    
    requiredFields.forEach(field => {
        if (!field.value.trim()) {
            field.classList.add('is-invalid');
            isValid = false;
        } else {
            field.classList.remove('is-invalid');
        }
    });
    
    return isValid;
}

function debounce(func, wait) {
    let timeout;
    return function(...args) {
        clearTimeout(timeout);
        timeout = setTimeout(() => func.apply(this, args), wait);
    };
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-IN', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
    });
}

function formatDateTime(dateString) {
    const date = new Date(dateString);
    return date.toLocaleString('en-IN', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}