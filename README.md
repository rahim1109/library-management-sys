# Library Management System

A comprehensive library management system built with Flask, MySQL, HTML, and CSS.

## Features

- User authentication (login/register)
- Role-based access control (admin, staff, reader)
- Book management (add, edit, delete)
- Publisher management
- Reader management
- Staff management
- Borrow/return functionality
- Responsive design

## Prerequisites

- Python 3.7+
- MySQL Server
- pip (Python package manager)

## Installation

1. Clone the repository or download the source code

2. Create a virtual environment (optional but recommended):
   ```
   python -m venv venv
   venv\Scripts\activate  # On Windows
   source venv/bin/activate  # On macOS/Linux
   ```

3. Install the required packages:
   ```
   pip install -r requirements.txt
   ```

4. Set up the MySQL database:
   - Make sure MySQL server is running
   - Create a database named `library_management`
   - Import the schema from `schema.sql`:
     ```
     mysql -u root -p < schema.sql
     ```
   - Or run the SQL commands in the `schema.sql` file using a MySQL client

5. Configure the database connection in `app.py`:
   ```python
   app.config['MYSQL_HOST'] = 'localhost'
   app.config['MYSQL_USER'] = 'root'  # Replace with your MySQL username
   app.config['MYSQL_PASSWORD'] = ''  # Replace with your MySQL password
   app.config['MYSQL_DB'] = 'library_management'
   ```

## Running the Application

1. Start the Flask application:
   ```
   python app.py
   ```

2. Open a web browser and navigate to:
   ```
   http://localhost:5000
   ```

3. Default admin credentials:
   - Username: admin
   - Password: admin123

## Project Structure

- `app.py`: Main application file
- `schema.sql`: Database schema and initial data
- `templates/`: HTML templates
- `static/css/`: CSS stylesheets
- `requirements.txt`: Required Python packages

## User Roles

- **Admin**: Full access to all features
- **Staff**: Can manage books, publishers, and readers
- **Reader**: Can browse books and borrow/return books

## License

This project is licensed under the MIT License - see the LICENSE file for details.