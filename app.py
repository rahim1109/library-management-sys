from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_mysqldb import MySQL
import MySQLdb.cursors
import re
from functools import wraps
from datetime import datetime, timedelta

app = Flask(__name__)

# Secret key for session
app.secret_key = 'your_secret_key'

# MySQL configurations
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'Admin@123'  
app.config['MYSQL_DB'] = 'library_management'

# Initialize MySQL
mysql = MySQL(app)

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'loggedin' not in session:
            flash('Please log in to access this page', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Admin required decorator
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'loggedin' not in session or session['role'] != 'admin':
            flash('Admin access required for this page', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

# Routes
@app.route('/')
def index():
    if 'loggedin' in session and session['role'] == 'admin':
        # Get dashboard statistics
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        
        # Total books
        cursor.execute('SELECT COUNT(*) as total_books, SUM(quantity) as total_copies FROM books')
        book_stats = cursor.fetchone()
        
        # Total users
        cursor.execute('SELECT COUNT(*) as total FROM users WHERE role = "reader"')
        reader_stats = cursor.fetchone()
        
        # Total publishers
        cursor.execute('SELECT COUNT(*) as total FROM publishers')
        publisher_stats = cursor.fetchone()
        
        # Total borrows
        cursor.execute('SELECT COUNT(*) as total FROM borrows')
        borrow_stats = cursor.fetchone()
        
        # Recent books
        cursor.execute('SELECT * FROM books ORDER BY created_at DESC LIMIT 5')
        recent_books = cursor.fetchall()
        
        # Recent borrows
        cursor.execute('''
            SELECT b.*, books.title, users.username 
            FROM borrows b
            JOIN books ON b.book_id = books.id
            JOIN users ON b.user_id = users.id
            ORDER BY b.created_at DESC LIMIT 5
        ''')
        recent_borrows = cursor.fetchall()
        
        # Overdue books
        cursor.execute('''
            SELECT b.*, books.title, users.username 
            FROM borrows b
            JOIN books ON b.book_id = books.id
            JOIN users ON b.user_id = users.id
            WHERE b.due_date < CURDATE() AND b.status = 'borrowed'
            LIMIT 5
        ''')
        overdue_books = cursor.fetchall()
        
        return render_template('index.html', 
                              book_stats=book_stats,
                              reader_stats=reader_stats,
                              publisher_stats=publisher_stats,
                              borrow_stats=borrow_stats,
                              recent_books=recent_books,
                              recent_borrows=recent_borrows,
                              overdue_books=overdue_books)
    else:
          return render_template('index.html',
        book_stats={'total_books': 0, 'total_copies': 0},
        reader_stats={'total': 0},
        publisher_stats={'total': 0},
        borrow_stats={'total': 0},
        recent_books=[],
        recent_borrows=[],
        overdue_books=[]
    )

# Authentication routes
@app.route('/login', methods=['GET', 'POST'])
def login():
    msg = ''
    if request.method == 'POST' and 'username' in request.form and 'password' in request.form:
        username = request.form['username']
        password = request.form['password']

        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)

        cursor.execute('''
            SELECT * FROM users 
            WHERE username = %s AND password = %s 
            AND role IN ('admin', 'reader')
        ''', (username, password))

        user = cursor.fetchone()

        if user:
            session['loggedin'] = True
            session['id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']

            flash('Login successful!', 'success')

            if user['role'] == 'admin':
                return redirect(url_for('index'))
            else:
                return redirect(url_for('user_dashboard'))
        else:
            msg = 'Incorrect username/password!'

    return render_template('login.html', msg=msg)

@app.route('/register', methods=['GET', 'POST'])
def register():
    msg = ''
    if request.method == 'POST' and 'username' in request.form and 'password' in request.form and 'email' in request.form:
        username = request.form['username']
        password = request.form['password']
        email = request.form['email']
        role = 'reader'  # Default role
        
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('SELECT * FROM users WHERE username = %s', (username,))
        account = cursor.fetchone()
        
        if account:
            msg = 'Account already exists!'
        elif not re.match(r'[^@]+@[^@]+\.[^@]+', email):
            msg = 'Invalid email address!'
        elif not re.match(r'[A-Za-z0-9]+', username):
            msg = 'Username must contain only characters and numbers!'
        elif not username or not password or not email:
            msg = 'Please fill out the form!'
        else:
            cursor.execute('INSERT INTO users (username, password, email, role) VALUES (%s, %s, %s, %s)', 
                          (username, password, email, role))
            mysql.connection.commit()
            msg = 'You have successfully registered!'
    
    return render_template('register.html', msg=msg)

@app.route('/logout')
def logout():
    session.pop('loggedin', None)
    session.pop('id', None)
    session.pop('username', None)
    session.pop('role', None)

    flash('Logged out successfully', 'success')
    return redirect(url_for('login'))

# Book routes
@app.route('/books')
@login_required
def books():
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('''
        SELECT b.*, p.name as publisher_name 
        FROM books b
        LEFT JOIN publishers p ON b.publisher_id = p.id
    ''')
    books = cursor.fetchall()
    return render_template('books.html', books=books)

@app.route('/add_book', methods=['GET', 'POST'])
@admin_required
def add_book():
    if request.method == 'POST':
        title = request.form['title']
        author = request.form['author']
        publisher_id = request.form['publisher_id']
        isbn = request.form['isbn']
        quantity = request.form['quantity']
        
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('INSERT INTO books (title, author, publisher_id, isbn, quantity) VALUES (%s, %s, %s, %s, %s)',
                      (title, author, publisher_id, isbn, quantity))
        mysql.connection.commit()
        flash('Book added successfully!', 'success')
        return redirect(url_for('books'))
    
    # Get publishers for dropdown
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('SELECT * FROM publishers')
    publishers = cursor.fetchall()
    
    return render_template('add_book.html', publishers=publishers)

@app.route('/edit_book/<int:id>', methods=['GET', 'POST'])
@admin_required
def edit_book(id):
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('SELECT * FROM books WHERE id = %s', (id,))
    book = cursor.fetchone()
    
    if request.method == 'POST':
        title = request.form['title']
        author = request.form['author']
        publisher_id = request.form['publisher_id']
        isbn = request.form['isbn']
        quantity = request.form['quantity']
        
        cursor.execute('UPDATE books SET title = %s, author = %s, publisher_id = %s, isbn = %s, quantity = %s WHERE id = %s',
                      (title, author, publisher_id, isbn, quantity, id))
        mysql.connection.commit()
        flash('Book updated successfully!', 'success')
        return redirect(url_for('books'))
    
    # Get publishers for dropdown
    cursor.execute('SELECT * FROM publishers')
    publishers = cursor.fetchall()
    
    return render_template('edit_book.html', book=book, publishers=publishers)

@app.route('/delete_book/<int:id>')
@admin_required
def delete_book(id):
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('DELETE FROM books WHERE id = %s', (id,))
    mysql.connection.commit()
    flash('Book deleted successfully!', 'success')
    return redirect(url_for('books'))

# Reader routes
@app.route('/readers')
@admin_required
def readers():
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('SELECT * FROM users WHERE role = "reader"')
    readers = cursor.fetchall()
    return render_template('readers.html', readers=readers)

@app.route('/add_reader', methods=['GET', 'POST'])
@admin_required
def add_reader():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        email = request.form['email']
        
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('SELECT * FROM users WHERE username = %s', (username,))
        account = cursor.fetchone()
        
        if account:
            flash('Username already exists!', 'danger')
        else:
            cursor.execute('INSERT INTO users (username, password, email, role) VALUES (%s, %s, %s, %s)', 
                          (username, password, email, 'reader'))
            mysql.connection.commit()
            flash('Reader added successfully!', 'success')
            return redirect(url_for('readers'))
    
    return render_template('add_reader.html')

@app.route('/delete_reader/<int:id>')
@admin_required
def delete_reader(id):
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('DELETE FROM users WHERE id = %s AND role = "reader"', (id,))
    mysql.connection.commit()
    flash('Reader deleted successfully!', 'success')
    return redirect(url_for('readers'))

# Staff routes
@app.route('/staff')
@admin_required
def staff():
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('SELECT * FROM users WHERE role = "staff"')
    staff = cursor.fetchall()
    return render_template('staff.html', staff=staff)

@app.route('/add_staff', methods=['GET', 'POST'])
@admin_required
def add_staff():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        email = request.form['email']
        
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('SELECT * FROM users WHERE username = %s', (username,))
        account = cursor.fetchone()
        
        if account:
            flash('Username already exists!', 'danger')
        else:
            cursor.execute('INSERT INTO users (username, password, email, role) VALUES (%s, %s, %s, %s)', 
                          (username, password, email, 'staff'))
            mysql.connection.commit()
            flash('Staff added successfully!', 'success')
            return redirect(url_for('staff'))
    
    return render_template('add_staff.html')

@app.route('/delete_staff/<int:id>')
@admin_required
def delete_staff(id):
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('DELETE FROM users WHERE id = %s AND role = "staff"', (id,))
    mysql.connection.commit()
    flash('Staff deleted successfully!', 'success')
    return redirect(url_for('staff'))

# Publisher routes
@app.route('/publishers')
@login_required
def publishers():
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('SELECT * FROM publishers')
    publishers = cursor.fetchall()
    return render_template('publishers.html', publishers=publishers)

@app.route('/add_publisher', methods=['GET', 'POST'])
@admin_required
def add_publisher():
    if request.method == 'POST':
        name = request.form['name']
        address = request.form['address']
        phone = request.form['phone']
        email = request.form['email']
        
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('INSERT INTO publishers (name, address, phone, email) VALUES (%s, %s, %s, %s)',
                      (name, address, phone, email))
        mysql.connection.commit()
        flash('Publisher added successfully!', 'success')
        return redirect(url_for('publishers'))
    
    return render_template('add_publisher.html')

@app.route('/edit_publisher/<int:id>', methods=['GET', 'POST'])
@admin_required
def edit_publisher(id):
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('SELECT * FROM publishers WHERE id = %s', (id,))
    publisher = cursor.fetchone()
    
    if request.method == 'POST':
        name = request.form['name']
        address = request.form['address']
        phone = request.form['phone']
        email = request.form['email']
        
        cursor.execute('UPDATE publishers SET name = %s, address = %s, phone = %s, email = %s WHERE id = %s',
                      (name, address, phone, email, id))
        mysql.connection.commit()
        flash('Publisher updated successfully!', 'success')
        return redirect(url_for('publishers'))
    
    return render_template('edit_publisher.html', publisher=publisher)

@app.route('/delete_publisher/<int:id>')
@admin_required
def delete_publisher(id):
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('DELETE FROM publishers WHERE id = %s', (id,))
    mysql.connection.commit()
    flash('Publisher deleted successfully!', 'success')
    return redirect(url_for('publishers'))

# Borrow/Return routes
@app.route('/borrows')
@login_required
def borrows():
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    
    if session['role'] == 'admin':
        cursor.execute('''
            SELECT b.*, books.title, users.username 
            FROM borrows b
            JOIN books ON b.book_id = books.id
            JOIN users ON b.user_id = users.id
            ORDER BY b.created_at DESC
        ''')
    else:
        cursor.execute('''
            SELECT b.*, books.title, users.username 
            FROM borrows b
            JOIN books ON b.book_id = books.id
            JOIN users ON b.user_id = users.id
            WHERE b.user_id = %s
            ORDER BY b.created_at DESC
        ''', (session['id'],))
    
    borrows = cursor.fetchall()
    return render_template('borrows.html', borrows=borrows)

@app.route('/borrow_book', methods=['GET', 'POST'])
@admin_required
def borrow_book():
    if request.method == 'POST':
        book_id = request.form['book_id']
        user_id = request.form['user_id']
        
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        
        # Check if book is available
        cursor.execute('SELECT quantity FROM books WHERE id = %s', (book_id,))
        book = cursor.fetchone()
        
        if book and book['quantity'] > 0:
            # Update book quantity
            cursor.execute('UPDATE books SET quantity = quantity - 1 WHERE id = %s', (book_id,))
            
            # Create borrow record
            cursor.execute('''
                INSERT INTO borrows (book_id, user_id, borrow_date, due_date, status)
                VALUES (%s, %s, CURDATE(), DATE_ADD(CURDATE(), INTERVAL 14 DAY), 'borrowed')
            ''', (book_id, user_id))
            
            mysql.connection.commit()
            flash('Book borrowed successfully!', 'success')
        else:
            flash('Book not available for borrowing', 'danger')
        
        return redirect(url_for('borrows'))
    
    # Get available books
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('SELECT * FROM books WHERE quantity > 0')
    books = cursor.fetchall()
    
    # Get readers
    cursor.execute('SELECT * FROM users WHERE role = "reader"')
    readers = cursor.fetchall()
    
    return render_template('borrow_book.html', books=books, readers=readers)

@app.route('/return_self', methods=['POST'])
@login_required
def return_self():
    borrow_id = request.form['borrow_id']

    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)

    # Get borrow record
    cursor.execute('SELECT * FROM borrows WHERE id = %s', (borrow_id,))
    borrow = cursor.fetchone()

    if borrow and borrow['status'] == 'borrowed':
        # Update borrow status
        cursor.execute('''
            UPDATE borrows 
            SET return_date = CURDATE(), status = 'returned' 
            WHERE id = %s
        ''', (borrow_id,))

        # Increase book quantity
        cursor.execute('''
            UPDATE books 
            SET quantity = quantity + 1 
            WHERE id = %s
        ''', (borrow['book_id'],))

        mysql.connection.commit()
        flash('Book returned successfully!', 'success')
    else:
        flash('Return failed', 'danger')

    return redirect(url_for('user_dashboard'))

@app.route('/user_dashboard')
@login_required
def user_dashboard():
    if session['role'] != 'reader':
        return redirect(url_for('index'))

    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)

    # My borrowed books
    cursor.execute('''
        SELECT b.*, books.title 
        FROM borrows b
        JOIN books ON b.book_id = books.id
        WHERE b.user_id = %s
    ''', (session['id'],))
    my_books = cursor.fetchall()

    # All books
    cursor.execute('SELECT * FROM books')
    books = cursor.fetchall()

    # ✅ ADD THIS PART
    cursor.execute('SELECT book_id FROM borrows WHERE user_id = %s AND status = "borrowed"', (session['id'],))
    borrowed = cursor.fetchall()
    borrowed_ids = [b['book_id'] for b in borrowed]

    return render_template('user_dashboard.html',
                           my_books=my_books,
                           books=books,
                           borrowed_ids=borrowed_ids)

@app.route('/borrow_self', methods=['POST'])
@login_required
def borrow_self():
    book_id = request.form['book_id']
    user_id = session['id']

    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)

    # check availability
    cursor.execute('SELECT quantity FROM books WHERE id = %s', (book_id,))
    book = cursor.fetchone()

    if book and book['quantity'] > 0:
        cursor.execute('UPDATE books SET quantity = quantity - 1 WHERE id = %s', (book_id,))

        cursor.execute('''
            INSERT INTO borrows (book_id, user_id, borrow_date, due_date, status)
            VALUES (%s, %s, CURDATE(), DATE_ADD(CURDATE(), INTERVAL 14 DAY), 'borrowed')
        ''', (book_id, user_id))

        mysql.connection.commit()
        flash('Book borrowed successfully!', 'success')
    else:
        flash('Book not available', 'danger')

    return redirect(url_for('user_dashboard'))

if __name__ == '__main__':
    app.run(debug=True)

