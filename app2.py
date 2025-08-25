from flask import Flask, render_template, request, redirect, url_for, flash, session, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import padding 
import sqlite3
import os

# Flask App Setup
app = Flask(__name__, template_folder='templates')
app.secret_key = 'your_secret_key'

# Directories for File Storage
UPLOAD_FOLDER = 'uploads'
ENCRYPTED_FOLDER = 'encrypted'
DECRYPTED_FOLDER = 'decrypted'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(ENCRYPTED_FOLDER, exist_ok=True)
os.makedirs(DECRYPTED_FOLDER, exist_ok=True)

# SQLite Database Setup
DB_FILE = 'users.db'

# Initialize Database
def init_db():
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        cursor.execute('''CREATE TABLE IF NOT EXISTS users (
            email TEXT PRIMARY KEY,
            password TEXT
        )''')
        conn.commit()

init_db()

# Helper Function to Encrypt Files (AES/ DES)
def encrypt_file(input_file, output_file, key, algorithm):
    with open(input_file, 'rb') as f:
        data = f.read()

    key = key.encode().ljust(16, b'\0')[:16]  # Ensure the key is 16 bytes
    iv = b'1234567890123456'  # Initialization vector

    if algorithm == 'aes':
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    elif algorithm == 'des':
        cipher = Cipher(algorithms.TripleDES(key), modes.CBC(iv), backend=default_backend())
    else:
        raise ValueError("Unsupported algorithm")

    padder = padding.PKCS7(algorithms.AES.block_size).padder()
    padded_data = padder.update(data) + padder.finalize()

    encryptor = cipher.encryptor()
    encrypted_data = encryptor.update(padded_data) + encryptor.finalize()

    with open(output_file, 'wb') as f:
        f.write(encrypted_data)

# Helper Function to Decrypt Files (AES/ DES)
def decrypt_file(input_file, output_file, key, algorithm):
    with open(input_file, 'rb') as f:
        encrypted_data = f.read()

    key = key.encode().ljust(16, b'\0')[:16]  # Ensure the key is 16 bytes
    iv = b'1234567890123456'  # Initialization vector

    if algorithm == 'aes':
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    elif algorithm == 'des':
        cipher = Cipher(algorithms.TripleDES(key), modes.CBC(iv), backend=default_backend())
    else:
        raise ValueError("Unsupported algorithm")

    decryptor = cipher.decryptor()
    decrypted_data = decryptor.update(encrypted_data) + decryptor.finalize()

    unpadder = padding.PKCS7(algorithms.AES.block_size).unpadder()
    original_data = unpadder.update(decrypted_data) + unpadder.finalize()

    with open(output_file, 'wb') as f:
        f.write(original_data)

# Home route
@app.route('/')
def home():
    return redirect('/register')  # Redirect to login by default

# Routes
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
            if cursor.fetchone():
                flash('Email already registered.', 'danger')
                return redirect(url_for('register'))
            
            hashed_password = generate_password_hash(password)
            cursor.execute("INSERT INTO users (email, password) VALUES (?, ?)", (email, hashed_password))
            conn.commit()

        flash('Registration successful. Please login.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        # Check if user exists in the database
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
            user = cursor.fetchone()

            if user:
                # Compare the password entered by the user with the stored password
                stored_password = user[1]  # Assuming password is the second column in the table
                if check_password_hash(stored_password, password):
                    session['user'] = email  # Set session variable to remember the logged-in user
                    return redirect(url_for('dashboard'))
                else:
                    flash('Incorrect password. Please try again.', 'danger')
            else:
                flash('Email not found. Please register.', 'danger')

    return render_template('login.html')  # Ensure this path is correct


@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html')  # Your dashboard page

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

@app.route('/encrypt', methods=['GET', 'POST'])
def encrypt():
    if 'user' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        try:
            file = request.files['file']
            key = request.form['key']
            algorithm = request.form['algorithm']

            if not file or not key or not algorithm:
                flash('Please provide all details.', 'danger')
                return redirect(url_for('encrypt'))

            input_path = os.path.join(UPLOAD_FOLDER, file.filename)
            file.save(input_path)

            encrypted_filename = f"{file.filename}.enc"
            encrypted_path = os.path.join(ENCRYPTED_FOLDER, encrypted_filename)
            encrypt_file(input_path, encrypted_path, key, algorithm)

            flash('File encrypted successfully.', 'success')
            return redirect(url_for('download_encrypted', filename=encrypted_filename))

        except Exception as e:
            flash(f'Error during encryption: {e}', 'danger')

    return render_template('encrypt.html')


@app.route('/decrypt', methods=['GET', 'POST'])
def decrypt():
    if 'user' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        try:
            file = request.files['file']
            key = request.form['key']
            algorithm = request.form['algorithm']

            if not file or not key or not algorithm:
                flash('Please provide all details.', 'danger')
                return redirect(url_for('decrypt'))

            input_path = os.path.join(UPLOAD_FOLDER, file.filename)
            file.save(input_path)

            decrypted_filename = f"{file.filename}.dec"
            decrypted_path = os.path.join(DECRYPTED_FOLDER, decrypted_filename)
            decrypt_file(input_path, decrypted_path, key, algorithm)

            flash('File decrypted successfully.', 'success')
            return redirect(url_for('download_decrypted', filename=decrypted_filename))

        except Exception as e:
            flash(f'Error during decryption: {e}', 'danger')

    return render_template('decrypt.html')

@app.route('/download_encrypted/<filename>')
def download_encrypted(filename):
    return send_from_directory(ENCRYPTED_FOLDER, filename, as_attachment=True)

@app.route('/download_decrypted/<filename>')
def download_decrypted(filename):
    return send_from_directory(DECRYPTED_FOLDER, filename, as_attachment=True)

# Run the app
if __name__ == '__main__':
    app.run(debug=True)
