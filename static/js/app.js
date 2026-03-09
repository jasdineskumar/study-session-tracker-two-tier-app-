/* Study Session Tracker — client-side JS */

document.addEventListener('DOMContentLoaded', function () {

    // Default the date input to today if not already set
    const dateInput = document.getElementById('session_date');
    if (dateInput && !dateInput.value) {
        const today = new Date().toISOString().split('T')[0];
        dateInput.value = today;
    }

    // Delete session via fetch (DELETE request), then remove row from DOM
    document.querySelectorAll('.btn-delete').forEach(function (btn) {
        btn.addEventListener('click', function () {
            const sessionId = btn.dataset.id;
            if (!confirm('Delete this study session?')) return;

            fetch('/sessions/' + sessionId, { method: 'DELETE' })
                .then(function (res) {
                    if (res.ok) {
                        const row = document.getElementById('row-' + sessionId);
                        if (row) row.remove();
                    } else {
                        alert('Could not delete session. Please try again.');
                    }
                })
                .catch(function () {
                    alert('Network error. Please try again.');
                });
        });
    });

});
