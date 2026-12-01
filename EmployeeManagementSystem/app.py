from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from pathlib import Path

app = Flask(__name__)
app.secret_key = "employee-system-demo-key"
DB_PATH = Path(__file__).with_name("employees.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_code TEXT NOT NULL UNIQUE,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                email TEXT,
                phone TEXT,
                department TEXT NOT NULL,
                position TEXT NOT NULL,
                salary REAL DEFAULT 0,
                start_date TEXT,
                status TEXT NOT NULL DEFAULT 'ทำงาน'
            )
        """)
        count = db.execute("SELECT COUNT(*) FROM employees").fetchone()[0]
        if count == 0:
            demo = [
                ("EMP001","สมชาย","ใจดี","somchai@example.com","0812345678","IT","นักพัฒนาระบบ",35000,"2024-01-15","ทำงาน"),
                ("EMP002","สุดา","รักงาน","suda@example.com","0823456789","ทรัพยากรบุคคล","เจ้าหน้าที่ HR",28000,"2023-08-01","ทำงาน"),
                ("EMP003","กิตติ","มั่นคง","kitti@example.com","0834567890","บัญชี","นักบัญชี",32000,"2022-05-10","ลาพักงาน"),
            ]
            db.executemany("""INSERT INTO employees
                (employee_code,first_name,last_name,email,phone,department,position,salary,start_date,status)
                VALUES (?,?,?,?,?,?,?,?,?,?)""", demo)

@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    with get_db() as db:
        if q:
            employees = db.execute("""SELECT * FROM employees
                WHERE employee_code LIKE ? OR first_name LIKE ? OR last_name LIKE ?
                OR department LIKE ? OR position LIKE ? ORDER BY id DESC""",
                tuple([f"%{q}%"] * 5)).fetchall()
        else:
            employees = db.execute("SELECT * FROM employees ORDER BY id DESC").fetchall()
        total = db.execute("SELECT COUNT(*) FROM employees").fetchone()[0]
        active = db.execute("SELECT COUNT(*) FROM employees WHERE status='ทำงาน'").fetchone()[0]
        departments = db.execute("SELECT COUNT(DISTINCT department) FROM employees").fetchone()[0]
    return render_template("index.html", employees=employees, q=q,
                           total=total, active=active, departments=departments)

@app.route("/add", methods=["GET", "POST"])
def add_employee():
    if request.method == "POST":
        data = [request.form.get(k, "").strip() for k in
                ("employee_code","first_name","last_name","email","phone","department","position","salary","start_date","status")]
        if not all(data[i] for i in (0,1,2,5,6)):
            flash("กรุณากรอก รหัส ชื่อ นามสกุล แผนก และตำแหน่งให้ครบ", "error")
            return render_template("form.html", employee=None)
        try:
            with get_db() as db:
                db.execute("""INSERT INTO employees
                    (employee_code,first_name,last_name,email,phone,department,position,salary,start_date,status)
                    VALUES (?,?,?,?,?,?,?,?,?,?)""",
                    (*data[:7], float(data[7] or 0), data[8], data[9] or "ทำงาน"))
            flash("เพิ่มข้อมูลพนักงานเรียบร้อยแล้ว", "success")
            return redirect(url_for("index"))
        except sqlite3.IntegrityError:
            flash("รหัสพนักงานนี้มีอยู่แล้ว กรุณาใช้รหัสอื่น", "error")
    return render_template("form.html", employee=None)

@app.route("/edit/<int:employee_id>", methods=["GET", "POST"])
def edit_employee(employee_id):
    with get_db() as db:
        employee = db.execute("SELECT * FROM employees WHERE id=?", (employee_id,)).fetchone()
        if employee is None:
            flash("ไม่พบข้อมูลพนักงาน", "error")
            return redirect(url_for("index"))
        if request.method == "POST":
            data = [request.form.get(k, "").strip() for k in
                    ("employee_code","first_name","last_name","email","phone","department","position","salary","start_date","status")]
            try:
                db.execute("""UPDATE employees SET employee_code=?,first_name=?,last_name=?,email=?,
                    phone=?,department=?,position=?,salary=?,start_date=?,status=? WHERE id=?""",
                    (*data[:7], float(data[7] or 0), data[8], data[9] or "ทำงาน", employee_id))
                flash("แก้ไขข้อมูลพนักงานเรียบร้อยแล้ว", "success")
                return redirect(url_for("index"))
            except sqlite3.IntegrityError:
                flash("รหัสพนักงานซ้ำกับข้อมูลที่มีอยู่", "error")
    return render_template("form.html", employee=employee)

@app.route("/delete/<int:employee_id>", methods=["POST"])
def delete_employee(employee_id):
    with get_db() as db:
        db.execute("DELETE FROM employees WHERE id=?", (employee_id,))
    flash("ลบข้อมูลพนักงานเรียบร้อยแล้ว", "success")
    return redirect(url_for("index"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
