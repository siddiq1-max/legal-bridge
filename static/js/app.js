document.addEventListener('DOMContentLoaded', function () {
    // Auto-dismiss non-error toast/alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert.lb-auto-dismiss');
    alerts.forEach(function (alertEl) {
        setTimeout(function () {
            if (window.bootstrap && bootstrap.Alert) {
                const instance = bootstrap.Alert.getOrCreateInstance(alertEl);
                instance.close();
            }
        }, 5000);
    });

    // Enable Bootstrap client-side validation feedback
    const forms = document.querySelectorAll('.needs-validation');
    Array.from(forms).forEach(function (form) {
        form.addEventListener('submit', function (event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        }, false);
    });
});
