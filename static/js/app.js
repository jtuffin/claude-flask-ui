// Claude Web Interface - Frontend JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Auto-dismiss alerts after 5 seconds
    setTimeout(function() {
        var alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
        alerts.forEach(function(alert) {
            var bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        });
    }, 5000);

    // Add loading states to form submissions
    var forms = document.querySelectorAll('form');
    forms.forEach(function(form) {
        form.addEventListener('submit', function(e) {
            var submitBtn = form.querySelector('button[type="submit"]');
            if (submitBtn) {
                var originalText = submitBtn.innerHTML;
                submitBtn.disabled = true;
                submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';
                
                // Re-enable after 10 seconds as fallback
                setTimeout(function() {
                    submitBtn.disabled = false;
                    submitBtn.innerHTML = originalText;
                }, 10000);
            }
        });
    });
});

// Utility functions
function showToast(message, type = 'info') {
    // Create toast element
    var toastContainer = document.querySelector('.toast-container') || createToastContainer();
    
    var toastId = 'toast-' + Date.now();
    var toastHtml = `
        <div class="toast" id="${toastId}" role="alert" aria-live="assertive" aria-atomic="true" data-bs-delay="5000">
            <div class="toast-header">
                <i class="fas fa-${getToastIcon(type)} me-2 text-${type}"></i>
                <strong class="me-auto">Notification</strong>
                <button type="button" class="btn-close" data-bs-dismiss="toast" aria-label="Close"></button>
            </div>
            <div class="toast-body">
                ${message}
            </div>
        </div>
    `;
    
    toastContainer.insertAdjacentHTML('beforeend', toastHtml);
    
    var toastElement = document.getElementById(toastId);
    var toast = new bootstrap.Toast(toastElement);
    toast.show();
    
    // Remove from DOM after hiding
    toastElement.addEventListener('hidden.bs.toast', function() {
        toastElement.remove();
    });
}

function createToastContainer() {
    var container = document.createElement('div');
    container.className = 'toast-container position-fixed top-0 end-0 p-3';
    container.style.zIndex = '1050';
    document.body.appendChild(container);
    return container;
}

function getToastIcon(type) {
    switch(type) {
        case 'success': return 'check-circle';
        case 'error':
        case 'danger': return 'exclamation-circle';
        case 'warning': return 'exclamation-triangle';
        default: return 'info-circle';
    }
}

// API helper functions
async function apiCall(url, options = {}) {
    const defaultOptions = {
        headers: {
            'Content-Type': 'application/json',
        },
    };
    
    const mergedOptions = { ...defaultOptions, ...options };
    
    try {
        const response = await fetch(url, mergedOptions);
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.error || `HTTP error! status: ${response.status}`);
        }
        
        return data;
    } catch (error) {
        console.error('API call failed:', error);
        throw error;
    }
}

// Claude-specific functions
async function testClaudeConnection() {
    try {
        const data = await apiCall('/api/claude/test');
        
        if (data.working) {
            showToast(`✅ Claude CLI is working! Version: ${data.version || 'Unknown'}`, 'success');
        } else {
            showToast(`❌ Claude CLI is not working. Please check your installation.`, 'error');
        }
        
        return data;
    } catch (error) {
        showToast(`❌ Error testing Claude CLI: ${error.message}`, 'error');
        throw error;
    }
}

async function sendPromptAsync(sessionId, prompt) {
    try {
        const data = await apiCall('/api/claude/prompt', {
            method: 'POST',
            body: JSON.stringify({
                session_id: sessionId,
                prompt: prompt
            })
        });
        
        return data;
    } catch (error) {
        showToast(`Error sending prompt: ${error.message}`, 'error');
        throw error;
    }
}

// Project management functions
async function createProject(projectData) {
    try {
        const data = await apiCall('/api/projects', {
            method: 'POST',
            body: JSON.stringify(projectData)
        });
        
        showToast('Project created successfully!', 'success');
        return data;
    } catch (error) {
        showToast(`Error creating project: ${error.message}`, 'error');
        throw error;
    }
}

async function getProjects() {
    try {
        return await apiCall('/api/projects');
    } catch (error) {
        showToast(`Error loading projects: ${error.message}`, 'error');
        throw error;
    }
}

// Session management functions
async function getSessionMessages(sessionId) {
    try {
        return await apiCall(`/api/sessions/${sessionId}/messages`);
    } catch (error) {
        showToast(`Error loading messages: ${error.message}`, 'error');
        throw error;
    }
}

// Real-time chat functionality (if needed in the future)
function initializeChat(sessionId) {
    // This could be extended to support WebSocket connections
    // for real-time updates in the future
    console.log('Chat initialized for session:', sessionId);
}

// Form validation helpers
function validateProjectForm(form) {
    const name = form.querySelector('[name="name"]').value.trim();
    const directoryPath = form.querySelector('[name="directory_path"]').value.trim();
    
    if (!name) {
        showToast('Project name is required', 'error');
        return false;
    }
    
    if (directoryPath && !isValidPath(directoryPath)) {
        showToast('Please enter a valid directory path', 'error');
        return false;
    }
    
    return true;
}

function isValidPath(path) {
    // Basic path validation - can be enhanced
    return path.length > 0 && !path.includes('<') && !path.includes('>');
}

// Local storage helpers
function saveToLocalStorage(key, data) {
    try {
        localStorage.setItem(key, JSON.stringify(data));
    } catch (error) {
        console.warn('Failed to save to localStorage:', error);
    }
}

function loadFromLocalStorage(key) {
    try {
        const data = localStorage.getItem(key);
        return data ? JSON.parse(data) : null;
    } catch (error) {
        console.warn('Failed to load from localStorage:', error);
        return null;
    }
}

// Export functions for global access
window.ClaudeWeb = {
    showToast,
    testClaudeConnection,
    sendPromptAsync,
    createProject,
    getProjects,
    getSessionMessages,
    validateProjectForm,
    saveToLocalStorage,
    loadFromLocalStorage
};