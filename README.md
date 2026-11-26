# Aaradhya Setu -- Puja Booking Management System

A web-based Puja Booking Management System built as part of the Aaradhya
Setu SDE Intern assignment. The application provides an admin dashboard
to manage devotee bookings, track Puja progress, view notifications, and
export booking records.

## Features

-   **Dashboard overview** -- View booking statistics and booking
    information.
-   **Booking management** -- Create, view, edit, and delete Puja
    bookings.
-   **Booking details** -- Store devotee name, Puja name, booking date,
    and amount.
-   **Status tracking** -- Move bookings through the workflow:
    1.  Booking Confirmed
    2.  Puja Started
    3.  Puja Completed
    4.  Video Available
-   **Notifications** -- Generate and view notifications when relevant
    booking actions take place.
-   **Search and filters** -- Find bookings and filter them by status.
-   **Sorting** -- Sort booking records using available table options.
-   **CSV export** -- Export booking records for further use.

## Tech Stack

  Technology   Purpose
  ------------ ----------------------------------------
  Python       Backend programming
  Flask        Web framework and REST API
  SQLite       Database
  HTML         Page structure
  CSS          Styling and responsive layout
  JavaScript   Frontend interactions and API requests

## Project Structure

``` text
Aaradhya/
├── app.py
├── requirements.txt
├── .gitignore
├── templates/
│   └── index.html
└── static/
    ├── style.css
    ├── frontend-additions.css
    └── script.js
```

The SQLite database (`database.db`) is created locally by the
application and is excluded from Git.

## Getting Started

### Prerequisites

-   Python 3.9 or later
-   pip

### 1. Clone the repository

``` bash
git clone https://github.com/AbhisekChandra-SenGupta1/aaradhya-setu-puja-booking-system.git
cd aaradhya-setu-puja-booking-system
```

### 2. Create and activate a virtual environment

**Windows PowerShell:**

``` powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

``` bash
pip install -r requirements.txt
```

### 4. Run the application

``` bash
python app.py
```

### 5. Open the dashboard

Visit:

``` text
http://127.0.0.1:5000/
```

## Database

The application uses SQLite for local data storage. Database
initialization is handled by the Flask application. Booking and
notification records are stored in the local `database.db` file.

## Notes

-   This project is intended as an assignment/demo application.
-   The database file is local and is not committed to the repository.
-   Run the application locally using the steps above.

## Future Improvements

-   Add authentication and role-based access for administrators.
-   Add pagination for larger booking lists.
-   Add automated tests for API endpoints and booking workflows.
-   Add deployment configuration for hosting the application online.

------------------------------------------------------------------------

Built with Python, Flask, SQLite, HTML, CSS, and JavaScript.
