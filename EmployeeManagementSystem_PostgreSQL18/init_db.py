import os
from datetime import date
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash
from app import app, db, User, Employee

load_dotenv()

with app.app_context():
    db.create_all()

    admin_username = os.getenv("ADMIN_USERNAME", "admin")
    admin_password = os.getenv("ADMIN_PASSWORD", "Admin1234!")
    admin = User.query.filter_by(username=admin_username).first()
    if not admin:
        admin = User(
            username=admin_username,
            password_hash=generate_password_hash(admin_password),
            full_name="System Administrator",
            role="admin"
        )
        db.session.add(admin)

    if Employee.query.count() == 0:
        demo_rows = [
            Employee(employee_code="EMP001", first_name="สมชาย", last_name="ใจดี",
                     email="somchai@example.com", phone="0812345678",
                     department="IT", position="นักพัฒนาระบบ", salary=35000,
                     start_date=date.fromisoformat("2024-01-15"), status="ทำงาน"),
            Employee(employee_code="EMP002", first_name="สุดา", last_name="รักงาน",
                     email="suda@example.com", phone="0823456789",
                     department="ทรัพยากรบุคคล", position="เจ้าหน้าที่ HR", salary=28000,
                     start_date=date.fromisoformat("2023-08-01"), status="ทำงาน"),
            Employee(employee_code="EMP003", first_name="กิตติ", last_name="มั่นคง",
                     email="kitti@example.com", phone="0834567890",
                     department="บัญชี", position="นักบัญชี", salary=32000,
                     start_date=date.fromisoformat("2022-05-10"), status="ลาพักงาน"),
        ]
        db.session.add_all(demo_rows)

    db.session.commit()
    print("สร้างตารางและข้อมูลเริ่มต้นเรียบร้อย")
    print(f"บัญชีเริ่มต้น: {admin_username}")
    print("รหัสผ่านเริ่มต้นอ่านจาก ADMIN_PASSWORD ในไฟล์ .env (ค่าเริ่มต้น Admin1234!)")
