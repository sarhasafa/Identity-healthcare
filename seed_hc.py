from app import app
from models import db, User, Patient
from werkzeug.security import generate_password_hash

def seed():
    with app.app_context():
        print("Resetting Healthcare DB...")
        db.drop_all()
        db.create_all()
        
        doctor = User(full_name="Dr. Safa", email="ssarhasafa20@gmail.com", 
                        password_hash=generate_password_hash("Ayurvedic@123", method='scrypt'), 
                        role="Doctor")
        db.session.add(doctor)
        db.session.commit()
        
        # Patients - Encrypted via model properties automatically
        p1 = Patient(name="John Doe", age=45, diagnosis="Chronic Hypertension", 
                       vital_signs="BP: 145/95, HR: 88, SpO2: 98%", status="Caution",
                       assigned_doctor_id=doctor.id)
        p2 = Patient(name="Elena Gilbert", age=24, diagnosis="Type 1 Diabetes Management", 
                       vital_signs="Glucose: 110mg/dL, HR: 72", status="Stable",
                       assigned_doctor_id=doctor.id)
        p3 = Patient(name="Niklaus Mikaelson", age=1000, diagnosis="Critical Cardiac Arrhythmia", 
                       vital_signs="HR: 130 bpm (Irregular), BP: 90/60", status="Critical",
                       assigned_doctor_id=doctor.id)
        
        db.session.add_all([p1, p2, p3])
        db.session.commit()
        print("Healthcare Seeding Successful.")

if __name__ == "__main__":
    seed()
