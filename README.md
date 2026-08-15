# Bus Ticket Booking System

A beginner-friendly web application developed using Python, Flask and SQLite.

## Features
- User registration and login
- Password hashing
- Bus listing
- Seat availability
- Ticket booking
- Automatic fare calculation
- My Bookings page
- Booking cancellation
- SQLite database integration

## Project Structure

bus_ticket_booking_system/
├── app.py
├── requirements.txt
├── README.md
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── register.html
│   ├── login.html
│   ├── book.html
│   └── bookings.html
└── static/
    └── style.css

## Run the Project

1. Install Python 3.
2. Open terminal inside this folder.
3. Create a virtual environment:

   python -m venv venv

4. Activate it.

Windows:
   venv\Scripts\activate

5. Install dependencies:

   pip install -r requirements.txt

6. Run:

   python app.py

7. Open:
   http://127.0.0.1:5000

The SQLite database `bus_booking.db` is created automatically.

## Technologies
Python, Flask, SQLite, HTML, CSS, Jinja2
