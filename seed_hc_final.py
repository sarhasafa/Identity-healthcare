import os
from app import app, db
from models import User, Patient, Role, Permission, VitalHistory, AuditLog, Task, Order
from werkzeug.security import generate_password_hash
from datetime import datetime, timedelta

def run_seed():
    with app.app_context():
        print("PURGING SYSTEM DATA...")
        db.drop_all()
        db.create_all()

        print("INITIALIZING CLINICAL ROLES & PERMISSIONS...")
        
        # 1. Create Roles
        role_admin = Role(name="Admin", description="Total system oversight and maintenance control")
        role_doctor = Role(name="Doctor", description="Clinical assessment and order entry authority")
        role_nurse = Role(name="Nurse", description="Patient monitoring and bedside care execution")
        db.session.add_all([role_admin, role_doctor, role_nurse])
        db.session.commit()

        # 2. Create Permissions
        p_px = Permission(name="prescribe_meds", description="Can issue clinical orders")
        p_phi = Permission(name="view_phi", description="Can access patient case histories")
        p_audit = Permission(name="view_audit", description="Can access system compliance logs")
        db.session.add_all([p_px, p_phi, p_audit])
        db.session.commit()

        # 3. Create Staff
        admin = User(
            full_name="Ayurvedic Administrator",
            email="25671@yenepoya.edu.in",
            password_hash=generate_password_hash("Ayurvedic@123", method='scrypt'),
            pass_prefix="Ay", pass_suffix="23",
            role="Admin",
            role_id=role_admin.id
        )

        doctor1 = User(
            full_name="Dr. Ananth Kamath",
            email="ananthkamath916@gmail.com",
            password_hash=generate_password_hash("Ayurvedic@123", method='scrypt'),
            pass_prefix="Ay", pass_suffix="23",
            role="Doctor",
            role_id=role_doctor.id
        )

        nurse = User(
            full_name="Nurse Kamath",
            email="kamathbro99@gmail.com",
            password_hash=generate_password_hash("Ayurvedic@123", method='scrypt'),
            pass_prefix="Ay", pass_suffix="23",
            role="Nurse",
            role_id=role_nurse.id
        )

        db.session.add_all([admin, doctor1, nurse])
        db.session.commit()

        print("ENCRYPTING PATIENT CASE HISTORIES...")
        # 4. Create Patients
        p1 = Patient(
            name="Rajeev Menon", age=58,
            diagnosis="Acute Myocardial Infarction (STEMI). Troponin-I elevated. Scheduled for PCI.",
            vital_signs="BP: 155/98 mmHg | HR: 112 bpm | SpO2: 93%",
            status="Critical", assigned_doctor_id=doctor1.id, assigned_nurse_id=nurse.id
        )
        p2 = Patient(
            name="Fatima Al-Rashid", age=34,
            diagnosis="Type 2 Diabetes Mellitus with Peripheral Neuropathy.",
            vital_signs="BP: 128/82 mmHg | HR: 78 bpm | SpO2: 98%",
            status="Caution", assigned_doctor_id=doctor1.id, assigned_nurse_id=nurse.id
        )
        p3 = Patient(
            name="Samuel Okonkwo", age=72,
            diagnosis="Community-Acquired Pneumonia (CAP). Sputum culture pending.",
            vital_signs="BP: 100/65 mmHg | HR: 105 bpm | SpO2: 88%",
            status="Critical", assigned_doctor_id=doctor1.id, assigned_nurse_id=nurse.id
        )

        db.session.add_all([p1, p2, p3])
        db.session.commit()

        print("SEEDING CLINICAL TELEMETRY...")
        # 5. Add Vital History
        v1 = VitalHistory(patient_id=p1.id, heart_rate=112, blood_pressure="155/98", spo2=93, temperature=98.4)
        v2 = VitalHistory(patient_id=p1.id, heart_rate=115, blood_pressure="158/100", spo2=92, temperature=98.6)
        db.session.add_all([v1, v2])

        print("ESTABLISHING AUDIT LOGS...")
        # 6. Add Audit Logs
        l1 = AuditLog(user_id=admin.id, action="MAINTENANCE_MODE_ACCESS", role="Admin", ip_address="127.0.0.1")
        l2 = AuditLog(user_id=doctor1.id, action="PHI_ACCESS", phi_accessed=p1.name, role="Doctor", ip_address="127.0.0.1")
        db.session.add_all([l1, l2])

        print("ASSIGNING NURSING TASKS...")
        # 7. Add Nursing Tasks
        t1 = Task(patient_id=p1.id, nurse_id=nurse.id, title="Quarterly Vitals Round", status="Pending")
        t2 = Task(patient_id=p3.id, nurse_id=nurse.id, title="Oxygen Level Check", status="Pending")
        db.session.add_all([t1, t2])

        db.session.commit()
        print("OPERATIONAL SEED COMPLETE.")
        print("Access: Admin/Doctor/Nurse — password: Ayurvedic@123")

if __name__ == "__main__":
    run_seed()
