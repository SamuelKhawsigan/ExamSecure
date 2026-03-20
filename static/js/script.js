// ExamSecure Phase 1 - Basic JavaScript
// Handles form validation and UI interactions

// Confirm actions using custom modal
function confirmAction(event, message) {
    event.preventDefault(); // Stop form submission
    
    const form = event.target.closest('form');
    if (!form) return false;

    const modalElement = document.getElementById('customConfirmModal');
    if (!modalElement) {
        // Fallback if modal isn't loaded
        if(confirm(message)) {
            form.submit();
        }
        return false;
    }

    const modal = new bootstrap.Modal(modalElement);
    document.getElementById('customConfirmMessage').textContent = message;
    
    const confirmBtn = document.getElementById('customConfirmBtn');
    
    // Remove previous event listeners to avoid multiple submissions
    const newConfirmBtn = confirmBtn.cloneNode(true);
    confirmBtn.parentNode.replaceChild(newConfirmBtn, confirmBtn);
    
    newConfirmBtn.addEventListener('click', function() {
        modal.hide();
        form.submit();
    });
    
    modal.show();
    return false;
}

// Auto-hide flash messages after 5 seconds
document.addEventListener('DOMContentLoaded', function () {
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.transition = 'opacity 0.5s';
            alert.style.opacity = '0';
            setTimeout(() => alert.remove(), 500);
        }, 5000);
    });
});

// Form validation
function validateForm(formId) {
    const form = document.getElementById(formId);
    if (!form) return true;

    const inputs = form.querySelectorAll('input[required], select[required]');
    let isValid = true;

    inputs.forEach(input => {
        if (!input.value.trim()) {
            input.style.borderColor = 'var(--danger-color)';
            isValid = false;
        } else {
            input.style.borderColor = 'var(--border-color)';
        }
    });

    if (!isValid) {
        alert('Please fill in all required fields.');
    }

    return isValid;
}

// Format datetime inputs for better UX
document.addEventListener('DOMContentLoaded', function () {
    const dateInputs = document.querySelectorAll('input[type="datetime-local"]');
    dateInputs.forEach(input => {
        if (!input.value) {
            // Set minimum date to today
            const now = new Date();
            now.setMinutes(now.getMinutes() - now.getTimezoneOffset());
            input.min = now.toISOString().slice(0, 16);
        }
    });
});
