# Employee Management System — PostgreSQL 18 Edition


### ตัวเลือกแผนกและตำแหน่ง

ในหน้าเพิ่ม/แก้ไขพนักงาน ช่องแผนกและตำแหน่งเป็น Dropdown ให้เลือก ไม่ต้องพิมพ์เอง
รายการตัวเลือกอยู่ด้านบนของ `app.py` ในตัวแปร `DEPARTMENT_OPTIONS` และ `POSITION_OPTIONS`
สามารถเพิ่มหรือลบรายการในสองตัวแปรนี้ได้โดยไม่ต้องแก้โครงสร้างตาราง PostgreSQL

ระบบจัดการข้อมูลพนักงานที่ต่อยอดจากโปรเจกต์ Flask เดิม เพิ่มหน้า Login, REST API แบบ JWT และเปลี่ยนฐานข้อมูลหลักเป็น PostgreSQL 18

## ความสามารถ
- หน้า Login/Logout สำหรับเว็บ และป้องกันหน้า Dashboard/CRUD ด้วย session
- จัดการข้อมูลพนักงาน: เพิ่ม แสดง ค้นหา แก้ไข ลบ
- REST API สำหรับ Health Check, Login, ดูผู้ใช้ปัจจุบัน และ CRUD พนักงาน
- API ใช้ JWT Bearer Token
- PostgreSQL 18 เป็นฐานข้อมูลหลัก เชื่อมต่อผ่าน psycopg 3 และ SQLAlchemy
- ดูตารางและข้อมูลผ่าน pgAdmin 4
- มี Postman Collection สำหรับทดสอบ API

## สิ่งที่ต้องติดตั้ง
- Python 3.10+
- PostgreSQL 18 Server
- pgAdmin 4 (เป็นเครื่องมือจัดการ PostgreSQL ไม่ใช่ตัวฐานข้อมูล)
- Postman

## A. สร้างฐานข้อมูลใน pgAdmin
1. เปิด pgAdmin 4 และเชื่อมต่อ PostgreSQL 18 Server (ใส่รหัสผ่านที่ตั้งไว้ตอนติดตั้ง PostgreSQL)
2. คลิกขวา Databases > Create > Database...
3. ตั้งชื่อ `employee_db` แล้วกด Save
   - หรือเปิด Query Tool ที่ฐานข้อมูล `postgres` แล้วรัน `CREATE DATABASE employee_db;`
4. คลิกฐานข้อมูล `employee_db` เพื่อเลือกใช้งาน
5. ตาราง `users` และ `employees` จะถูกสร้างจากคำสั่ง `python init_db.py` ในขั้นตอนถัดไป

## B. ตั้งค่าโปรเจกต์บน Windows
1. แตก ZIP ไปยังโฟลเดอร์ที่ต้องการ
2. เปิดโฟลเดอร์ด้วย VS Code หรือ File Explorer
3. คัดลอกไฟล์ `.env.example` แล้วเปลี่ยนชื่อสำเนาเป็น `.env`
4. เปิด `.env` แล้วแก้ `YOUR_POSTGRES_PASSWORD` ให้เป็นรหัสผ่าน PostgreSQL ของเครื่อง เช่น
   `DATABASE_URL=postgresql+psycopg://postgres:รหัสผ่านของคุณ@localhost:5432/employee_db`
   ถ้ารหัสผ่านมีอักขระพิเศษ เช่น @, #, / ต้อง URL-encode ก่อนใส่ใน URL
5. เปิด Terminal ในโฟลเดอร์โปรเจกต์ แล้วรัน:
   ```powershell
   py -m venv venv
   .\venv\Scripts\activate
   py -m pip install -r requirements.txt
   py init_db.py
   py app.py
   ```
6. เปิด Chrome ไปที่ `http://127.0.0.1:5000/login`

## บัญชีเริ่มต้นสำหรับทดสอบ
- Username: `admin`
- Password: `Admin1234!`

บัญชีนี้สร้างโดย `init_db.py` จากค่าเริ่มต้น หากต้องการเปลี่ยน ให้แก้ `ADMIN_USERNAME` และ `ADMIN_PASSWORD` ใน `.env` ก่อนรัน init_db ครั้งแรก
**เพื่อความปลอดภัย ให้เปลี่ยนรหัสผ่านเริ่มต้นก่อนใช้งานจริง** และอย่าเผยแพร่ไฟล์ `.env`

## C. ทดสอบ REST API ด้วย Postman
1. เปิด Postman > Import
2. เลือก `postman/EmployeeManagementSystem.postman_collection.json`
3. ให้ Flask ทำงานอยู่ที่ `http://127.0.0.1:5000`
4. ส่ง `01 - Health Check` ควรได้ `success: true` และ `database: connected`
5. ส่ง `02 - Login` โดย Collection จะบันทึก `access_token` ลงตัวแปร `token` อัตโนมัติ
6. ส่งรายการ `03 - Current User`, `04 - List Employees`, `05 - Search Employees`
7. ทดลอง Create / Update / Delete ตามลำดับ โดยแก้ ID ให้ตรงกับข้อมูลจริง

## D. API Endpoints
| Method | Endpoint | ใช้ทำอะไร | Auth |
|---|---|---|---|
| GET | `/api/health` | ตรวจ API และ DB | ไม่ต้อง |
| POST | `/api/auth/login` | เข้าสู่ระบบและรับ JWT | ไม่ต้อง |
| GET | `/api/auth/me` | ดูผู้ใช้จาก Token | Bearer JWT |
| GET | `/api/employees` | ดูพนักงานทั้งหมด | Bearer JWT |
| GET | `/api/employees?q=คำค้น` | ค้นหาพนักงาน | Bearer JWT |
| GET | `/api/employees/{id}` | ดูพนักงานรายคน | Bearer JWT |
| POST | `/api/employees` | เพิ่มพนักงาน | Bearer JWT |
| PUT | `/api/employees/{id}` | แก้ไขพนักงาน | Bearer JWT |
| DELETE | `/api/employees/{id}` | ลบพนักงาน | Bearer JWT |

### ตัวอย่าง Body สำหรับ Login
```json
{
  "username": "admin",
  "password": "Admin1234!"
}
```

### ตัวอย่าง Header สำหรับ API ที่ต้องยืนยันตัวตน
`Authorization: Bearer <access_token>`

### ตัวอย่าง Body สำหรับสร้างพนักงาน
```json
{
  "employee_code": "EMP100",
  "first_name": "ทดสอบ",
  "last_name": "ระบบ",
  "email": "test@example.com",
  "phone": "0890000000",
  "department": "IT",
  "position": "Tester",
  "salary": 25000,
  "start_date": "2025-01-15",
  "status": "ทำงาน"
}
```

## E. ดูข้อมูลใน pgAdmin
1. เปิด pgAdmin > Servers > PostgreSQL 18 > Databases > employee_db
2. เปิด Schemas > public > Tables
3. คลิกขวาตาราง `employees` หรือ `users` > View/Edit Data > All Rows
4. หรือเปิด Query Tool แล้วรัน:
   ```sql
   SELECT * FROM employees ORDER BY id;
   SELECT id, username, full_name, role FROM users;
   ```

## โครงสร้างโปรเจกต์
```text
EmployeeManagementSystem_PostgreSQL18/
├── app.py
├── init_db.py
├── requirements.txt
├── .env.example
├── README.md
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── index.html
│   └── form.html
├── static/style.css
├── sql/create_database.sql
└── postman/
    ├── EmployeeManagementSystem.postman_collection.json
    └── README_POSTMAN.md
```

## หมายเหตุด้านความปลอดภัยและการทดสอบ
- ต้องติดตั้งและเปิด PostgreSQL 18 Server ในเครื่องก่อน ระบบจึงจะเชื่อมฐานข้อมูลได้
- pgAdmin เป็นโปรแกรมจัดการฐานข้อมูล ไม่ใช่ PostgreSQL Server
- โค้ดนี้เตรียมการเชื่อมต่อ PostgreSQL และ API ไว้แล้ว แต่ยังต้องตั้งค่า `.env` ให้ตรงกับเครื่องก่อนใช้งาน
- ยังไม่ได้ทดสอบกับรหัสผ่าน/เซิร์ฟเวอร์ PostgreSQL ของเครื่องผู้ใช้ เพราะเป็นค่าที่อยู่ในเครื่องผู้ใช้
- ก่อนใช้งานจริงควรเปลี่ยน SECRET_KEY, JWT_SECRET_KEY และรหัสผ่าน admin, ปิด debug mode, ใช้ HTTPS และเพิ่มการจำกัดสิทธิ์ตามบทบาท
