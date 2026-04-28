from flask import Flask, render_template, redirect, url_for, request, flash, abort, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from authlib.integrations.flask_client import OAuth
from models import db, User, Patient, Role, Permission, VitalHistory, AuditLog, Task, Order
from functools import wraps
from flask_talisman import Talisman
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFProtect
import pyotp
import qrcode
import io
import base64
import os
from dotenv import load_dotenv
from flask_socketio import SocketIO, emit
import random
from datetime import datetime, timedelta

# Load environment variables from the root .env file
load_dotenv(override=True)

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('HC_SECRET_KEY', 'healthcare-secret-key-456')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///healthcare_users.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# OAuth Configuration
app.config['GOOGLE_CLIENT_ID'] = os.getenv('HC_GOOGLE_CLIENT_ID')
app.config['GOOGLE_CLIENT_SECRET'] = os.getenv('HC_GOOGLE_CLIENT_SECRET')

db.init_app(app)
csrf = CSRFProtect(app)
limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["500 per day", "100 per hour"],
    storage_uri="memory://"
)
import sys
# Python 3.12+ has removed ssl.wrap_socket, breaking current eventlet versions.
# We fallback to 'threading' for maximum compatibility on newer Python versions.
async_mode = 'threading' if sys.version_info >= (3, 12) else None
socketio = SocketIO(app, cors_allowed_origins="*", async_mode=async_mode)

# ═══════════════════════════════════════════
#  SECURITY UTILITIES & MIDDLEWARE
# ═══════════════════════════════════════════

def audit_log(action, phi_accessed=None):
    """Logs critical actions for HIPAA/Compliance."""
    user_id = None
    role = 'Guest'
    if current_user.is_authenticated:
        user_id = current_user.id
        role = getattr(current_user, 'role', 'Guest')
        
    new_log = AuditLog(
        user_id=user_id,
        action=action,
        role=role,
        ip_address=request.remote_addr,
        phi_accessed=phi_accessed
    )
    db.session.add(new_log)
    db.session.commit()

@app.before_request
def check_maintenance_mode():
    """Restricts access if system is in maintenance (Admin only)."""
    # Simple global flag for demo; in production use a DB setting or Env var
    if app.config.get('MAINTENANCE_MODE') and request.endpoint not in ['login', 'static', 'logout', 'login_google', 'google_callback']:
        if current_user.is_authenticated and current_user.role != 'Admin':
            logout_user()
            flash('System is currently undergoing scheduled maintenance. Please try again later.', 'warning')
            return redirect(url_for('login'))

def mfa_reauth_required(f):
    """Requires a fresh 2FA check for high-risk actions."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        mfa_verified_at = session.get('mfa_verified_at')
        if not mfa_verified_at:
            session['pending_reauth_endpoint'] = request.endpoint
            session['pending_reauth_args'] = kwargs
            return redirect(url_for('verify_2fa', reauth=True))
        
        # Check if re-auth is older than 5 minutes
        try:
            last_auth = datetime.fromisoformat(mfa_verified_at)
            if datetime.now() - last_auth > timedelta(minutes=5):
                session['pending_reauth_endpoint'] = request.endpoint
                session['pending_reauth_args'] = kwargs
                return redirect(url_for('verify_2fa', reauth=True))
        except ValueError:
            return redirect(url_for('verify_2fa', reauth=True))
            
        return f(*args, **kwargs)
    return decorated_function

# Security Headers (Anti-Hack)
csp = {
    'default-src': '\'self\'',
    'script-src': [
        '\'self\'',
        '\'unsafe-inline\'',
        'https://cdn.jsdelivr.net',
        'https://cdn.socket.io'
    ],
    'style-src': [
        '\'self\'',
        '\'unsafe-inline\'',
        'https://fonts.googleapis.com'
    ],
    'font-src': [
        '\'self\'',
        'https://fonts.gstatic.com'
    ],
    'img-src': ['\'self\'', 'data:', 'https://www.gstatic.com'],
    'connect-src': [
        '\'self\'', 
        'ws://127.0.0.1:5001', 
        'http://127.0.0.1:5001',
        'wss:',
        'ws:'
    ]
}
Talisman(app, content_security_policy=csp)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

oauth = OAuth(app)
google = oauth.register(
    name='google',
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={'scope': 'openid email profile'}
)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def role_required(role):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('login'))
            if current_user.role != role:
                abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role')

        user = User.query.filter_by(email=email).first()
        if user:
            flash('Email already exists.', 'error')
            return redirect(url_for('signup'))

        pass_prefix = None
        pass_suffix = None
        if password:
            padded_pass = (password * 4)[:4]
            if len(password) >= 4:
                pass_prefix = password[:2]
                pass_suffix = password[-2:]
            else:
                pass_prefix = padded_pass[:2]
                pass_suffix = padded_pass[-2:]

        new_user = User(
            full_name=full_name, 
            email=email, 
            password_hash=generate_password_hash(password, method='scrypt'),
            pass_prefix=pass_prefix,
            pass_suffix=pass_suffix,
            role=role
        )
        db.session.add(new_user)
        db.session.commit()
        flash('Account created! Please log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()

        if not user or not check_password_hash(user.password_hash, password):
            flash('Login failed. Check your credentials.', 'error')
            return redirect(url_for('login'))

        # Check for 2FA
        if user.is_2fa_enabled:
            session['pending_2fa_user_id'] = user.id
            return redirect(url_for('verify_2fa'))

        login_user(user)
        return redirect(url_for('dashboard'))

    return render_template('login.html')

@app.route('/login/google')
def login_google():
    redirect_uri = url_for('google_callback', _external=True)
    return google.authorize_redirect(redirect_uri)

@app.route('/login/google/callback')
def google_callback():
    token = google.authorize_access_token()
    user_info = token.get('userinfo')
    if not user_info:
        audit_log("GOOGLE_AUTH_FAILED", phi_accessed="Guest")
        flash('Google authentication failed. Signal interrupted.', 'error')
        return redirect(url_for('login'))
    
    user = User.query.filter_by(google_id=user_info['sub']).first()
    if not user:
        user = User.query.filter_by(email=user_info['email']).first()
        if user:
            user.google_id = user_info['sub']
        else:
            # 🏛️ Institutional Role Mapping (Sticky Identities)
            DOCTOR_EMAILS = ['ananthkamath916@gmail.com']
            NURSE_EMAILS = ['kamathbro99@gmail.com']
            ADMIN_EMAILS = ['25671@yenepoya.edu.in']

            if user_info['email'] in ADMIN_EMAILS:
                assigned_role = 'Admin'
            elif user_info['email'] in DOCTOR_EMAILS:
                assigned_role = 'Doctor'
            elif user_info['email'] in NURSE_EMAILS:
                assigned_role = 'Nurse'
            else:
                assigned_role = 'Nurse' # Universal default for organizational safety

            user = User(
                full_name=user_info['name'],
                email=user_info['email'],
                google_id=user_info['sub'],
                role=assigned_role
            )
            db.session.add(user)
        db.session.commit()
    
    # Audit trail for OAuth identity resolution
    audit_log(f"GOOGLE_LOGIN_SUCCESS: {user.role}", phi_accessed=user.full_name)

    if user.is_2fa_enabled:
        session['pending_2fa_user_id'] = user.id
        return redirect(url_for('verify_2fa'))

    login_user(user)
    session['mfa_verified_at'] = datetime.now().isoformat()
    return redirect(url_for('dashboard'))

# ═════ PASSWORD RESET PIPELINE ═════

@app.route('/reset-password', endpoint='reset_request', methods=['GET', 'POST'])
def reset_request():
    if request.method == 'POST':
        email = request.form.get('email')
        user = User.query.filter_by(email=email).first()
        if not user:
            flash('Origin unknown. Signal dropped.', 'error')
            return redirect(url_for('reset_request'))
        
        session['reset_user_id'] = user.id
        
        if user.is_2fa_enabled:
            return redirect(url_for('reset_mfa'))
        else:
            return redirect(url_for('reset_fallback'))
    return render_template('reset_request.html')

@app.route('/reset/mfa', endpoint='reset_mfa', methods=['GET', 'POST'])
def reset_mfa():
    user_id = session.get('reset_user_id')
    if not user_id:
        return redirect(url_for('reset_request'))
    user = User.query.get(user_id)
    
    if request.method == 'POST':
        otp = request.form.get('otp_code')
        if pyotp.TOTP(user.totp_secret).verify(otp):
            session['reset_authorized'] = True
            return redirect(url_for('reset_new'))
        else:
            flash('Invalid MFA code.', 'error')
    
    # We can reuse the verify_2fa template for MFA code entry
    return render_template('verify_2fa.html', reauth=True)

@app.route('/reset/fallback', endpoint='reset_fallback', methods=['GET', 'POST'])
def reset_fallback():
    user_id = session.get('reset_user_id')
    if not user_id:
        return redirect(url_for('reset_request'))
    user = User.query.get(user_id)
    
    if request.method == 'POST':
        prefix = request.form.get('prefix')
        suffix = request.form.get('suffix')
        # Check against DB, ignore case for usability but require match.
        # Fallback if admin didn't seed them: skip
        match_prefix = user.pass_prefix == prefix if user.pass_prefix else True
        match_suffix = user.pass_suffix == suffix if user.pass_suffix else True
        
        if match_prefix and match_suffix:
            session['reset_authorized'] = True
            return redirect(url_for('reset_new'))
        else:
            flash('Verification failed. Invalid fragments.', 'error')
    return render_template('reset_fallback.html')

@app.route('/reset/new-password', endpoint='reset_new', methods=['GET', 'POST'])
def reset_new():
    if not session.get('reset_authorized'):
        return redirect(url_for('reset_request'))
    
    if request.method == 'POST':
        password = request.form.get('password')
        confirm = request.form.get('confirm_password')
        if password != confirm:
            flash('Passwords do not match.', 'error')
            return redirect(url_for('reset_new'))
            
        user_id = session.get('reset_user_id')
        user = User.query.get(user_id)
        user.password_hash = generate_password_hash(password, method='scrypt')
        
        padded_pass = (password * 4)[:4]
        if len(password) >= 4:
            user.pass_prefix = password[:2]
            user.pass_suffix = password[-2:]
        else:
            user.pass_prefix = padded_pass[:2]
            user.pass_suffix = padded_pass[-2:]
            
        db.session.commit()
        session.pop('reset_user_id', None)
        session.pop('reset_authorized', None)
        flash('Identity credentials updated. Protocol accepted.', 'success')
        return redirect(url_for('login'))
        
    return render_template('reset_new.html')

# ═══════════════════════════════════

@app.route('/setup-2fa', methods=['GET', 'POST'])
@login_required
def setup_2fa():
    if request.method == 'POST':
        otp_code = request.form.get('otp_code')
        if not session.get('temp_totp_secret'):
            return redirect(url_for('setup_2fa'))
        
        totp = pyotp.TOTP(session['temp_totp_secret'])
        if totp.verify(otp_code):
            current_user.totp_secret = session['temp_totp_secret']
            current_user.is_2fa_enabled = True
            db.session.commit()
            session.pop('temp_totp_secret')
            flash('2FA has been successfully enabled!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid OTP code.', 'error')

    secret = pyotp.random_base32()
    session['temp_totp_secret'] = secret
    otp_uri = pyotp.totp.TOTP(secret).provisioning_uri(
        name=current_user.email, 
        issuer_name="Ayurvedic Health"
    )
    
    img = qrcode.make(otp_uri)
    buf = io.BytesIO()
    img.save(buf)
    qr_b64 = base64.b64encode(buf.getvalue()).decode('utf-8')
    
    return render_template('setup_2fa.html', qr_code=qr_b64, secret=secret)

@app.route('/verify-2fa', methods=['GET', 'POST'])
def verify_2fa():
    # If it's a re-auth, current_user is already logged in
    # If it's a first login, pending_2fa_user_id is in session
    target_user = None
    if current_user.is_authenticated:
        target_user = current_user
    elif 'pending_2fa_user_id' in session:
        target_user = User.query.get(session['pending_2fa_user_id'])
    
    if not target_user:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        otp_code = request.form.get('otp_code')
        totp = pyotp.TOTP(target_user.totp_secret)
        if totp.verify(otp_code):
            session['mfa_verified_at'] = datetime.now().isoformat()
            
            # Case 1: Initial Login MFA
            if not current_user.is_authenticated:
                login_user(target_user)
                session.pop('pending_2fa_user_id', None)
            
            # Case 2: Clinical Re-Auth
            flash('Identity Verified. Resuming Clinical Session.', 'success')
            endpoint = session.pop('pending_reauth_endpoint', 'dashboard')
            args = session.pop('pending_reauth_args', {})
            return redirect(url_for(endpoint, **args))
        else:
            audit_log("MFA_FAILED")
            flash('Invalid MFA code. Signal rejected.', 'error')
            
    return render_template('verify_2fa.html', reauth=request.args.get('reauth'))

# ═══════════════════════════════════════════
#  CLINICAL DASHBOARD & ACTIONS
# ═══════════════════════════════════════════

@app.route('/dashboard')
@login_required
def dashboard():
    audit_log("Accessed Main Dashboard")
    if current_user.role == 'Doctor':
        return redirect(url_for('doctor_dashboard'))
    elif current_user.role == 'Nurse':
        return redirect(url_for('nurse_dashboard'))
    elif current_user.role == 'Admin':
        return redirect(url_for('admin_dashboard'))
    return abort(403)

@app.route('/doctor')
@role_required('Doctor')
def doctor_dashboard():
    patients = Patient.query.filter_by(assigned_doctor_id=current_user.id).all()
    nurses = User.query.filter_by(role='Nurse').all()
    audit_log("Viewed My Patient Rounds")
    return render_template('doctor_dashboard.html', patients=patients, nurses=nurses)

@app.route('/doctor/add_patient', methods=['POST'])
@role_required('Doctor')
def add_patient():
    name = request.form.get('name')
    age = request.form.get('age')
    diagnosis = request.form.get('diagnosis')
    nurse_id = request.form.get('nurse_id')
    
    new_patient = Patient(
        name=name,
        age=age,
        diagnosis=diagnosis,
        vital_signs="Pending",
        status="Stable",
        assigned_doctor_id=current_user.id,
        assigned_nurse_id=nurse_id,
        is_claimed=True
    )
    db.session.add(new_patient)
    db.session.commit()
    audit_log("Created New Patient Record", phi_accessed=f"Patient ID PT-{new_patient.id + 1000}")
    flash(f"Patient {name} has been added and assigned.", 'success')
    return redirect(url_for('doctor_dashboard'))

@app.route('/doctor/claim_patient/<int:patient_id>', methods=['POST'])
@role_required('Doctor')
def claim_patient(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    patient.assigned_doctor_id = current_user.id
    patient.is_claimed = True
    db.session.commit()
    audit_log(f"Claimed Patient Assignment", phi_accessed=f"Patient ID PT-{patient.id + 1000}")
    flash(f"Patient {patient.name} successfully assigned to your rounds.", 'success')
    return redirect(url_for('doctor_dashboard'))

@app.route('/nurse/update_triage/<int:patient_id>', methods=['POST'])
@role_required('Nurse')
def update_triage(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    new_status = request.form.get('status')
    patient.status = new_status
    db.session.commit()
    audit_log(f"Triage Status Update: {new_status}", phi_accessed=f"Patient ID PT-{patient.id + 1000}")
    
    # Emit emergency alert if Critical
    if new_status == 'Critical':
        socketio.emit('emergency_alert', {'patient': patient.name, 'id': patient.id})
        
    flash(f"Triage status updated for {patient.name}.", 'success')
    return redirect(url_for('nurse_dashboard'))

@app.route('/nurse/log_vitals/<int:patient_id>', methods=['POST'])
@role_required('Nurse')
def log_vitals(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    vital_signs = request.form.get('vital_signs')
    patient.vital_signs = vital_signs
    db.session.commit()
    audit_log("Logged Patient Vitals (Encrypted)", phi_accessed=f"Patient ID PT-{patient.id + 1000}")
    flash(f"Vitals updated for {patient.name}.", 'success')
    return redirect(url_for('nurse_dashboard'))

@app.route('/doctor/prescribe/<int:patient_id>', methods=['POST'])
@role_required('Doctor')
@mfa_reauth_required
def prescribe_medication(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    medication = request.form.get('medication')
    dosage = request.form.get('dosage')
    is_high_risk = request.form.get('is_high_risk') == 'on'

    from models import Order
    new_order = Order(
        patient_id=patient.id,
        doctor_id=current_user.id,
        medication=medication,
        dosage=dosage,
        is_high_risk=is_high_risk,
        mfa_verified=True
    )
    db.session.add(new_order)
    db.session.commit()
    audit_log(f"Prescribed {medication}", phi_accessed=f"Patient ID PT-{patient.id + 1000}")
    flash(f"Order for {medication} confirmed via MFA Re-Auth.", 'success')
    return redirect(url_for('doctor_dashboard'))

@app.route('/nurse')
@role_required('Nurse')
def nurse_dashboard():
    patients = Patient.query.all()
    nurses = User.query.filter_by(role='Nurse').all()
    audit_log("Viewed Triage Unit Status")
    return render_template('nurse_dashboard.html', patients=patients, nurses=nurses)

@app.route('/admin')
@role_required('Admin')
def admin_dashboard():
    users = User.query.all()
    logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(10).all()
    audit_log("Accessed System Administration Dashboard")
    return render_template('admin_dashboard.html', users=users, logs=logs)

# ═══════════════════════════════════════════
#  ADMIN CONTROL & SYSTEM OPS
# ═══════════════════════════════════════════

@app.route('/admin/toggle-maintenance', methods=['POST'])
@role_required('Admin')
def toggle_maintenance():
    app.config['MAINTENANCE_MODE'] = not app.config.get('MAINTENANCE_MODE', False)
    audit_log(f"System Maintenance Mode: {'Enabled' if app.config['MAINTENANCE_MODE'] else 'Disabled'}")
    flash(f"Maintenance Mode {'Activated' if app.config['MAINTENANCE_MODE'] else 'Deactivated'}.", 'info')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/reset-2fa/<int:user_id>', methods=['POST'])
@role_required('Admin')
def reset_2fa(user_id):
    user = User.query.get_or_404(user_id)
    user.is_2fa_enabled = False
    user.totp_secret = None
    db.session.commit()
    audit_log(f"MFA Reset for User {user.email}")
    flash(f"TOTP credentials for {user.full_name} have been reset.", 'success')
    return redirect(url_for('admin_dashboard'))

# ═══════════════════════════════════════════
#  REAL-TIME TELEMETRY (SOCKETS)
# ═══════════════════════════════════════════

@socketio.on('request_vitals')
def handle_vitals_request(data):
    patient_id = data.get('patient_id')
    # Simulate streaming data
    vitals = {
        "heart_rate": random.randint(65, 115),
        "bp": f"{random.randint(110, 150)}/{random.randint(70, 95)}",
        "spo2": random.randint(92, 100)
    }
    emit('vitals_update', {**vitals, "patient_id": patient_id})

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    socketio.run(app, debug=True, port=5001)
