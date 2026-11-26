const STATUSES = [
    "Booking Confirmed",
    "Puja Started",
    "Puja Completed",
    "Video Available"
];

let bookings = [];

const $ = (id) => document.getElementById(id);

const money = (value) =>
    `₹${Number(value || 0).toLocaleString("en-IN", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    })}`;

const escapeHTML = (value) =>
    String(value ?? "").replace(/[&<>"']/g, ch => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    }[ch]));


async function loadData() {

    try {

        const response = await fetch("/api/bookings");

        if (!response.ok) {
            throw new Error("Could not load bookings");
        }

        bookings = await response.json();

        updateStats();
        renderBookings();

        await loadNotifications();

    } catch (error) {

        $("bookingTable").innerHTML =
            `<tr><td colspan="8">${escapeHTML(error.message)}. Please refresh.</td></tr>`;

    }
}


// Update dashboard statistics
function updateStats() {

    $("total").textContent = bookings.length;

    $("confirmed").textContent =
        bookings.filter(b => b.status === STATUSES[0]).length;

    $("completed").textContent =
        bookings.filter(b => b.status === STATUSES[2]).length;

    $("videos").textContent =
        bookings.filter(b => b.status === STATUSES[3]).length;

}


// Sorting functionality
function getSortedBookings(items) {

    const choice = $("bookingSort")?.value || "id-desc";

    const [field, direction] = choice.split("-");

    return [...items].sort((a, b) => {

        let av, bv;

        if (field === "devotee" || field === "status") {

            av = String(a[field] || "").toLowerCase();
            bv = String(b[field] || "").toLowerCase();

            return direction === "desc"
                ? bv.localeCompare(av)
                : av.localeCompare(bv);

        }

        if (field === "date") {

            av = a.booking_date || "";
            bv = b.booking_date || "";

        } else {

            av = Number(a[field] || 0);
            bv = Number(b[field] || 0);

        }

        return direction === "asc"
            ? (av > bv ? 1 : av < bv ? -1 : 0)
            : (av < bv ? 1 : av > bv ? -1 : 0);

    });

}


// Display bookings
function renderBookings() {

    const query = $("search").value.trim().toLowerCase();

    const status = $("statusFilter").value;

    const filtered = getSortedBookings(

        bookings.filter(b => {

            const matchesText = [
                b.id,
                b.devotee,
                b.puja
            ].some(v =>
                String(v ?? "").toLowerCase().includes(query)
            );

            return matchesText && (!status || b.status === status);

        })

    );

    if (!filtered.length) {

        $("bookingTable").innerHTML =
            '<tr><td colspan="8" class="empty-state">No bookings found.</td></tr>';

        return;

    }

    $("bookingTable").innerHTML = filtered.map(b => {

        const nextIndex = STATUSES.indexOf(b.status) + 1;

        const nextStatus = STATUSES[nextIndex];

        return `
            <tr>

                <td>#AS-${b.id}</td>

                <td>${escapeHTML(b.devotee)}</td>

                <td>${escapeHTML(b.puja)}</td>

                <td>${escapeHTML(b.booking_date || "—")}</td>

                <td>${money(b.amount)}</td>

                <td>
                    <span class="status-badge">
                        ${escapeHTML(b.status)}
                    </span>
                </td>

                <td>
                    <button
                        class="details-btn"
                        data-details-id="${b.id}"
                    >
                        View
                    </button>
                </td>

                <td class="action-cell">

                    <button
                        class="edit-btn"
                        data-edit-id="${b.id}"
                    >
                        Edit
                    </button>

                    <button
                        class="delete-btn"
                        data-delete-id="${b.id}"
                    >
                        Delete
                    </button>

                    ${nextStatus ? `
                        <button
                            class="action-btn"
                            data-booking-id="${b.id}"
                            data-next-status="${escapeHTML(nextStatus)}"
                        >
                            Next Status
                        </button>
                    ` : ""}

                </td>

            </tr>
        `;

    }).join("");

}


// Create a new booking
async function createBooking(event) {

    event.preventDefault();

    const payload = {

        devotee: $("newDevotee").value.trim(),

        puja: $("newPuja").value.trim(),

        booking_date: $("newBookingDate").value,

        amount: Number($("newAmount").value)

    };

    if (
        !payload.devotee ||
        !payload.puja ||
        !payload.booking_date ||
        !Number.isFinite(payload.amount) ||
        payload.amount < 0
    ) {

        alert("Please enter valid booking details.");

        return;

    }

    const button = $("createBookingBtn");

    button.disabled = true;

    try {

        const response = await fetch("/api/bookings", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(payload)

        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Could not create booking");
        }

        $("bookingForm").reset();

        $("newBookingDate").value =
            new Date().toISOString().slice(0, 10);

        await loadData();

        alert("Booking added successfully.");

    } catch (error) {

        alert(error.message);

    } finally {

        button.disabled = false;

    }

}


// Show booking details
function showBookingDetails(id) {

    const b = bookings.find(
        item => Number(item.id) === Number(id)
    );

    if (!b) return;

    $("bookingDetails").innerHTML = `

        <p><strong>Booking ID:</strong> #AS-${b.id}</p>

        <p><strong>Devotee:</strong> ${escapeHTML(b.devotee)}</p>

        <p><strong>Puja:</strong> ${escapeHTML(b.puja)}</p>

        <p><strong>Booking Date:</strong> ${escapeHTML(b.booking_date || "—")}</p>

        <p><strong>Amount:</strong> ${money(b.amount)}</p>

        <p><strong>Current Status:</strong> ${escapeHTML(b.status)}</p>

    `;

    const current = STATUSES.indexOf(b.status);

    $("workflowTracker").innerHTML = `

        <ol class="workflow-list">

            ${STATUSES.map((s, i) => `

                <li class="${i <= current ? "completed-step" : ""}">
                    ${escapeHTML(s)}
                </li>

            `).join("")}

        </ol>

    `;

    $("bookingModal").classList.add("show");

    $("bookingModal").setAttribute("aria-hidden", "false");

}


// Close modal
function closeModal() {

    $("bookingModal").classList.remove("show");

    $("bookingModal").setAttribute("aria-hidden", "true");

}


// Edit booking
async function editBooking(id) {

    const b = bookings.find(
        item => Number(item.id) === Number(id)
    );

    if (!b) return;

    const devotee = prompt("Devotee name:", b.devotee);

    if (devotee === null) return;

    const puja = prompt("Puja name:", b.puja);

    if (puja === null) return;

    const booking_date = prompt(
        "Booking date (YYYY-MM-DD):",
        b.booking_date || ""
    );

    if (booking_date === null) return;

    const amountText = prompt(
        "Booking amount:",
        b.amount ?? 0
    );

    if (amountText === null) return;

    const amount = Number(amountText);

    if (
        !devotee.trim() ||
        !puja.trim() ||
        !booking_date.trim() ||
        !Number.isFinite(amount) ||
        amount < 0
    ) {

        alert("Please enter valid values.");

        return;

    }

    try {

        const response = await fetch(`/api/bookings/${id}`, {

            method: "PUT",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({

                devotee: devotee.trim(),

                puja: puja.trim(),

                booking_date,

                amount

            })

        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Could not update booking");
        }

        await loadData();

    } catch (error) {

        alert(error.message);

    }

}


// Delete booking
async function deleteBooking(id) {

    if (!confirm("Are you sure you want to delete this booking?")) {
        return;
    }

    try {

        const response = await fetch(`/api/bookings/${id}`, {
            method: "DELETE"
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Could not delete booking");
        }

        await loadData();

    } catch (error) {

        alert(error.message);

    }

}


// Update booking status
async function updateStatus(id, status) {

    if (!confirm(`Move this booking to "${status}"?`)) {
        return;
    }

    try {

        const response = await fetch(`/api/bookings/${id}/status`, {

            method: "PUT",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({ status })

        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Could not update status");
        }

        await loadData();

    } catch (error) {

        alert(error.message);

    }

}


// Load notification history
async function loadNotifications() {

    try {

        const response = await fetch("/api/notifications");

        if (!response.ok) {
            throw new Error("Could not load notifications");
        }

        const notifications = await response.json();

        $("notificationList").innerHTML = notifications.length

            ? notifications.map(n => `

                <article class="notification-item">

                    <p>${escapeHTML(n.message)}</p>

                    <small>${escapeHTML(n.created_at || "")}</small>

                </article>

            `).join("")

            : "<p>No notifications yet.</p>";

    } catch (error) {

        $("notificationList").innerHTML =
            `<p>${escapeHTML(error.message)}</p>`;

    }

}


// Event listeners
$("bookingForm").addEventListener("submit", createBooking);

$("search").addEventListener("input", renderBookings);

$("statusFilter").addEventListener("change", renderBookings);

$("bookingSort").addEventListener("change", renderBookings);

$("refreshBtn").addEventListener("click", loadData);

$("closeModal").addEventListener("click", closeModal);

$("bookingModal").addEventListener("click", e => {

    if (e.target === $("bookingModal")) {
        closeModal();
    }

});


// Booking table actions
$("bookingTable").addEventListener("click", e => {

    const details = e.target.closest("[data-details-id]");

    const edit = e.target.closest("[data-edit-id]");

    const del = e.target.closest("[data-delete-id]");

    const action = e.target.closest("[data-booking-id]");

    if (details) {

        showBookingDetails(details.dataset.detailsId);

    } else if (edit) {

        editBooking(edit.dataset.editId);

    } else if (del) {

        deleteBooking(del.dataset.deleteId);

    } else if (action) {

        updateStatus(
            action.dataset.bookingId,
            action.dataset.nextStatus
        );

    }

});


// Set today's date by default
$("newBookingDate").value =
    new Date().toISOString().slice(0, 10);


// Initial load
loadData();