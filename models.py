from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from security_utils import shield

db = SQLAlchemy()

# ═══════════════════════════════════════════
#  IDENTITY & ACCESS MANAGEMENT (RBAC)
# ═══════════════════════════════════════════

class Role(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.String(255))
    permissions = db.relationship('Permission', secondary='role_permissions', backref=db.backref('roles', lazy='dynamic'))

class Permission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.String(255))

role_permissions = db.Table('role_permissions',
    db.Column('role_id', db.Integer, db.ForeignKey('role.id'), primary_key=True),
    db.Column('permission_id', db.Integer, db.ForeignKey('permission.id'), primary_key=True)
)

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=True)
    role = db.Column(db.String(50), nullable=False) 
    role_id = db.Column(db.Integer, db.ForeignKey('role.id'))
    
    # Security Fields
    pass_prefix = db.Column(db.String(2), nullable=True)
    pass_suffix = db.Column(db.String(2), nullable=True)
    google_id = db.Column(db.String(150), unique=True, nullable=True)
    totp_secret = db.Column(db.String(32), nullable=True)
    is_2fa_enabled = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True) 

    # Relationships
    user_role = db.relationship('Role', backref=db.backref('users', lazy=True))

    def __repr__(self):
        return f'<User {self.full_name} - {self.role}>'

# ═══════════════════════════════════════════
#  CLINICAL DATA ARCHITECTURE
# ═══════════════════════════════════════════

class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    _name = db.Column('name', db.String(512), nullable=False)
    age = db.Column(db.Integer)
    _diagnosis = db.Column('diagnosis', db.String(512))
    _vital_signs = db.Column('vital_signs', db.String(512)) 
    status = db.Column(db.String(50), default="Stable") 
    assigned_doctor_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    assigned_nurse_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    is_claimed = db.Column(db.Boolean, default=False)

    # Relationships
    vitals_history = db.relationship('VitalHistory', backref='patient', lazy=True)
    orders = db.relationship('Order', backref='patient', lazy=True)
    tasks = db.relationship('Task', backref='patient', lazy=True)

    @property
    def name(self):
        return shield.decrypt_data(self._name)

    @name.setter
    def name(self, value):
        self._name = shield.encrypt_data(value)

    @property
    def diagnosis(self):
        return shield.decrypt_data(self._diagnosis)

    @diagnosis.setter
    def diagnosis(self, value):
        self._diagnosis = shield.encrypt_data(value)

    @property
    def vital_signs(self):
        return shield.decrypt_data(self._vital_signs)

    @vital_signs.setter
    def vital_signs(self, value):
        self._vital_signs = shield.encrypt_data(value)

class VitalHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    heart_rate = db.Column(db.Integer)
    blood_pressure = db.Column(db.String(20))
    spo2 = db.Column(db.Integer)
    temperature = db.Column(db.Float)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    nurse_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    title = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(50), default="Pending") # Pending, Completed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    medication = db.Column(db.String(150), nullable=False)
    dosage = db.Column(db.String(50))
    is_high_risk = db.Column(db.Boolean, default=False)
    status = db.Column(db.String(50), default="Pending") 
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

# ═══════════════════════════════════════════
#  AUDIT & COMPLIANCE
# ═══════════════════════════════════════════

class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    action = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50))
    ip_address = db.Column(db.String(45))
    phi_accessed = db.Column(db.String(100), nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
