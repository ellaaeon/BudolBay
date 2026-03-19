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

function approve_seller(profileId) {
    if (confirm('Are you sure you want to approve this seller?')) {
        const csrftoken = getCookie('csrftoken');
        fetch(`/admin/crud_app/userprofile/${profileId}/approve/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': csrftoken,
            },
        }).then(response => {
            if (response.ok) {
                location.reload();
            }
        });
    }
}

function reject_seller(profileId) {
    const reason = prompt('Please enter rejection reason:');
    if (reason !== null) {
        const csrftoken = getCookie('csrftoken');
        fetch(`/admin/crud_app/userprofile/${profileId}/reject/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': csrftoken,
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ reason: reason })
        }).then(response => {
            if (response.ok) {
                location.reload();
            }
        });
    }
} 