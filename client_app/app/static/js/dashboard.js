const API = "/client-api/leaves";
const csrfToken = document.querySelector('meta[name="csrf-token"]').content;

let leaveRecords = [];

function notify(message) {
    $("#toastMessage").text(message);

    const toast = bootstrap.Toast.getOrCreateInstance(
        document.getElementById("notificationToast")
    );

    toast.show();
}

function escapeHtml(value) {
    return $("<div>").text(value == null ? "" : String(value)).html();
}

function apiCall(method, url, data = null) {
    return $.ajax({
        url: url,
        method: method,
        contentType: "application/json",
        headers: {"X-CSRFToken": csrfToken},
        data: data ? JSON.stringify(data) : undefined
    });
}

function showError(xhr) {
    const message = xhr.responseJSON?.error || "Something went wrong";

    notify(message);

    if (xhr.status === 401) {
        window.location.href = "/login";
    }
}

function loadStatistics() {
    apiCall("GET", API + "/statistics")
        .done(function(data) {
            $("#total").text(data.total);
            $("#pending").text(data.pending);
            $("#approved").text(data.approved);
            $("#rejected").text(data.rejected);
        })
        .fail(showError);
}

function statusBadge(status) {
    const colors = {
        pending: "warning",
        approved: "success",
        rejected: "danger",
        cancelled: "secondary"
    };

    return `<span class="badge bg-${colors[status] || "secondary"}">
        ${escapeHtml(status)}
    </span>`;
}

let currentPage = 1;
let totalPages = 1;

function loadLeaves() {
    const status = $("#statusFilter").val();
    const search = $("#searchInput").val() || "";

    const params = new URLSearchParams({
        status: status,
        search: search,
        page: currentPage,
        per_page: 10
    });

    apiCall("GET", "/client-api/reports/leaves?" + params.toString())
        .done(function(data) {
            leaveRecords = data.leaves;
            totalPages = data.pages;

            renderLeaves(data.leaves);

            $("#paginationInfo").text(
                "Page " + data.page + " of " +
                Math.max(data.pages, 1) +
                " | " + data.total + " requests"
            );

            $("#prevPage").prop("disabled", !data.has_prev);
            $("#nextPage").prop("disabled", !data.has_next);
        })
        .fail(showError);
}

function renderLeaves(leaves) {
    const tbody = $("#leaveTable");
    tbody.empty();

    if (!leaves.length) {
        tbody.append(
            '<tr><td colspan="7" class="text-center text-muted">' +
            'No leave requests found.</td></tr>'
        );
        return;
    }

    leaves.forEach(function(leave) {
        let actions = '<span class="text-muted">—</span>';

        if (leave.status === "pending") {
            if (USER_ROLE === "admin") {
                actions = `
                    <button class="btn btn-sm btn-success"
                        data-action="approve" data-id="${leave.id}">
                        Approve
                    </button>
                    <button class="btn btn-sm btn-outline-danger"
                        data-action="reject" data-id="${leave.id}">
                        Reject
                    </button>
                `;
            } else {
                actions = `
                    <button class="btn btn-sm btn-outline-primary"
                        data-action="edit" data-id="${leave.id}">
                        Edit
                    </button>
                    <button class="btn btn-sm btn-outline-danger"
                        data-action="cancel" data-id="${leave.id}">
                        Cancel
                    </button>
                `;
            }
        }

        tbody.append(`
            <tr>
                <td>#${leave.id}</td>
                <td>${escapeHtml(leave.employee_name)}</td>
                <td>${escapeHtml(leave.leave_type)}</td>
                <td>${escapeHtml(leave.start_date)}<br>
                    <small class="text-muted">to ${escapeHtml(leave.end_date)}</small>
                </td>
                <td>${escapeHtml(leave.reason)}</td>
                <td>${statusBadge(leave.status)}</td>
                <td>${actions}</td>
            </tr>
        `);
    });
}

function refreshDashboard() {
    loadStatistics();
    loadLeaves();
}

$("#statusFilter").on("change", function() {
    currentPage = 1;
    loadLeaves();
});

$("#searchButton").on("click", function() {
    currentPage = 1;
    loadLeaves();
});

$("#searchInput").on("keydown", function(event) {
    if (event.key === "Enter") {
        currentPage = 1;
        loadLeaves();
    }
});

$("#prevPage").on("click", function() {
    if (currentPage > 1) {
        currentPage--;
        loadLeaves();
    }
});

$("#nextPage").on("click", function() {
    if (currentPage < totalPages) {
        currentPage++;
        loadLeaves();
    }
});

$("#leaveForm").on("submit", function(event) {
    event.preventDefault();

    const leaveId = $("#editLeaveId").val();

    const payload = {
        leave_type: $("#leaveType").val(),
        start_date: $("#startDate").val(),
        end_date: $("#endDate").val(),
        reason: $("#reason").val()
    };

    const method = leaveId ? "PUT" : "POST";
    const url = leaveId ? API + "/" + leaveId : API;

    apiCall(method, url, payload)
        .done(function(data) {
            notify(data.message);

            bootstrap.Modal.getInstance(
                document.getElementById("leaveModal")
            ).hide();

            $("#leaveForm")[0].reset();
            $("#editLeaveId").val("");

            refreshDashboard();
        })
        .fail(showError);
});

$("#leaveTable").on("click", "button[data-action]", function() {
    const action = $(this).data("action");
    const id = Number($(this).data("id"));

    if (action === "edit") {
        const leave = leaveRecords.find(x => x.id === id);

        if (!leave) return;

        $("#editLeaveId").val(id);
        $("#leaveType").val(leave.leave_type);
        $("#startDate").val(leave.start_date);
        $("#endDate").val(leave.end_date);
        $("#reason").val(leave.reason);
        $("#leaveModalTitle").text("Edit Leave Request");

        bootstrap.Modal.getOrCreateInstance(
            document.getElementById("leaveModal")
        ).show();

        return;
    }

    if (action === "cancel") {
        if (!confirm("Cancel this leave request?")) return;

        apiCall("DELETE", API + "/" + id)
            .done(function(data) {
                notify(data.message);
                refreshDashboard();
            })
            .fail(showError);

        return;
    }

    if (action === "approve" || action === "reject") {
        const status = action === "approve" ? "approved" : "rejected";

        if (!confirm("Mark this request as " + status + "?")) return;

        const comment = prompt("Administrator comment (optional):", "");

        if (comment === null) return;

        apiCall("PATCH", API + "/" + id + "/decision", {
            status: status,
            admin_comment: comment
        })
        .done(function(data) {
            notify(data.message);
            refreshDashboard();
        })
        .fail(showError);
    }
});

const leaveModal = document.getElementById("leaveModal");

if (leaveModal) {
    leaveModal.addEventListener("hidden.bs.modal", function() {
        $("#leaveForm")[0].reset();
        $("#editLeaveId").val("");
        $("#leaveModalTitle").text("Apply for Leave");
    });
}

refreshDashboard();
