import os
from datetime import timedelta
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import (
    JWTManager, create_access_token, jwt_required, get_jwt_identity
)
from sqlalchemy import or_
from werkzeug.security import generate_password_hash, check_password_hash

load_dotenv()
app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-secret-key")
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5432/employee_db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", "change-this-jwt-secret")
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=8)

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "กรุณาเข้าสู่ระบบก่อนใช้งาน"
login_manager.login_message_category = "error"
jwt = JWTManager(app)

# รายการตัวเลือกในแบบฟอร์มพนักงาน (แก้ไขเพิ่ม/ลดได้จากส่วนนี้)
DEPARTMENT_OPTIONS = [
    "IT", "ทรัพยากรบุคคล", "บัญชี", "การเงิน", "ฝ่ายขาย",
    "การตลาด", "ธุรการ", "ผลิต", "จัดซื้อ", "คลังสินค้า",
]
POSITION_OPTIONS = [
    "ผู้จัดการ", "หัวหน้าแผนก", "เจ้าหน้าที่ทั่วไป", "นักพัฒนาระบบ",
    "เจ้าหน้าที่ HR", "นักบัญชี", "เจ้าหน้าที่การเงิน", "พนักงานขาย",
    "นักการตลาด", "เจ้าหน้าที่ธุรการ", "พนักงานฝ่ายผลิต",
    "เจ้าหน้าที่จัดซื้อ", "พนักงานคลังสินค้า",
]


@app.context_processor
def inject_form_options():
    return {
        "department_options": DEPARTMENT_OPTIONS,
        "position_options": POSITION_OPTIONS,
    }


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(160), nullable=False)
    role = db.Column(db.String(30), nullable=False, default="admin")
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Employee(db.Model):
    __tablename__ = "employees"
    id = db.Column(db.Integer, primary_key=True)
    employee_code = db.Column(db.String(30), unique=True, nullable=False)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(160))
    phone = db.Column(db.String(30))
    department = db.Column(db.String(100), nullable=False)
    position = db.Column(db.String(100), nullable=False)
    salary = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    start_date = db.Column(db.Date)
    status = db.Column(db.String(30), nullable=False, default="ทำงาน")
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    updated_at = db.Column(db.DateTime, server_default=db.func.now(), onupdate=db.func.now())

    def to_dict(self):
        return {
            "id": self.id,
            "employee_code": self.employee_code,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "email": self.email,
            "phone": self.phone,
            "department": self.department,
            "position": self.position,
            "salary": float(self.salary or 0),
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def parse_employee_payload(data):
    required = ["employee_code", "first_name", "last_name", "department", "position"]
    missing = [key for key in required if not str(data.get(key, "")).strip()]
    if missing:
        return None, f"กรุณากรอกข้อมูลที่จำเป็น: {', '.join(missing)}"
    try:
        salary = float(data.get("salary") or 0)
        if salary < 0:
            return None, "เงินเดือนต้องไม่ติดลบ"
    except (TypeError, ValueError):
        return None, "รูปแบบเงินเดือนไม่ถูกต้อง"
    start_date = None
    if data.get("start_date"):
        from datetime import date
        try:
            start_date = date.fromisoformat(data["start_date"])
        except ValueError:
            return None, "วันที่เริ่มงานต้องอยู่ในรูปแบบ YYYY-MM-DD"
    values = {
        "employee_code": str(data.get("employee_code", "")).strip(),
        "first_name": str(data.get("first_name", "")).strip(),
        "last_name": str(data.get("last_name", "")).strip(),
        "email": str(data.get("email", "")).strip() or None,
        "phone": str(data.get("phone", "")).strip() or None,
        "department": str(data.get("department", "")).strip(),
        "position": str(data.get("position", "")).strip(),
        "salary": salary,
        "start_date": start_date,
        "status": str(data.get("status") or "ทำงาน").strip(),
    }
    return values, None


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(request.args.get("next") or url_for("index"))
        flash("ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง", "error")
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("ออกจากระบบเรียบร้อยแล้ว", "success")
    return redirect(url_for("login"))


@app.route("/")
@login_required
def index():
    q = request.args.get("q", "").strip()
    query = Employee.query
    if q:
        pattern = f"%{q}%"
        query = query.filter(or_(
            Employee.employee_code.ilike(pattern),
            Employee.first_name.ilike(pattern),
            Employee.last_name.ilike(pattern),
            Employee.department.ilike(pattern),
            Employee.position.ilike(pattern)
        ))
    employees = query.order_by(Employee.id.desc()).all()
    total = Employee.query.count()
    active = Employee.query.filter_by(status="ทำงาน").count()
    departments = db.session.query(Employee.department).distinct().count()
    return render_template("index.html", employees=employees, q=q,
                           total=total, active=active, departments=departments)


@app.route("/add", methods=["GET", "POST"])
@login_required
def add_employee():
    if request.method == "POST":
        values, error = parse_employee_payload(request.form)
        if error:
            flash(error, "error")
            return render_template("form.html", employee=None)
        if Employee.query.filter_by(employee_code=values["employee_code"]).first():
            flash("รหัสพนักงานนี้มีอยู่แล้ว", "error")
            return render_template("form.html", employee=None)
        db.session.add(Employee(**values))
        db.session.commit()
        flash("เพิ่มข้อมูลพนักงานเรียบร้อยแล้ว", "success")
        return redirect(url_for("index"))
    return render_template("form.html", employee=None)


@app.route("/edit/<int:employee_id>", methods=["GET", "POST"])
@login_required
def edit_employee(employee_id):
    employee = db.session.get(Employee, employee_id)
    if employee is None:
        flash("ไม่พบข้อมูลพนักงาน", "error")
        return redirect(url_for("index"))
    if request.method == "POST":
        values, error = parse_employee_payload(request.form)
        if error:
            flash(error, "error")
            return render_template("form.html", employee=employee)
        duplicate = Employee.query.filter(
            Employee.employee_code == values["employee_code"],
            Employee.id != employee_id
        ).first()
        if duplicate:
            flash("รหัสพนักงานซ้ำกับข้อมูลอื่น", "error")
            return render_template("form.html", employee=employee)
        for key, value in values.items():
            setattr(employee, key, value)
        db.session.commit()
        flash("แก้ไขข้อมูลเรียบร้อยแล้ว", "success")
        return redirect(url_for("index"))
    return render_template("form.html", employee=employee)


@app.route("/delete/<int:employee_id>", methods=["POST"])
@login_required
def delete_employee(employee_id):
    employee = db.session.get(Employee, employee_id)
    if employee:
        db.session.delete(employee)
        db.session.commit()
        flash("ลบข้อมูลพนักงานเรียบร้อยแล้ว", "success")
    return redirect(url_for("index"))


# ------------------------- REST API -------------------------
@app.get("/api/health")
def api_health():
    try:
        db.session.execute(db.text("SELECT 1"))
        return jsonify({"success": True, "message": "API is running", "database": "connected"}), 200
    except Exception:
        db.session.rollback()
        return jsonify({"success": False, "message": "Database connection failed"}), 503


@app.post("/api/auth/login")
def api_login():
    data = request.get_json(silent=True) or {}
    user = User.query.filter_by(username=data.get("username", "")).first()
    if not user or not user.check_password(data.get("password", "")):
        return jsonify({"success": False, "message": "ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง"}), 401
    token = create_access_token(identity=str(user.id))
    return jsonify({
        "success": True,
        "access_token": token,
        "token_type": "Bearer",
        "expires_in": 28800,
        "user": {"id": user.id, "username": user.username, "full_name": user.full_name, "role": user.role}
    }), 200


def api_user():
    identity = get_jwt_identity()
    return db.session.get(User, int(identity))


@app.get("/api/auth/me")
@jwt_required()
def api_me():
    user = api_user()
    if not user:
        return jsonify({"success": False, "message": "ไม่พบบัญชีผู้ใช้"}), 404
    return jsonify({"success": True, "user": {
        "id": user.id, "username": user.username, "full_name": user.full_name, "role": user.role
    }}), 200


@app.get("/api/employees")
@jwt_required()
def api_list_employees():
    q = request.args.get("q", "").strip()
    query = Employee.query
    if q:
        pattern = f"%{q}%"
        query = query.filter(or_(
            Employee.employee_code.ilike(pattern),
            Employee.first_name.ilike(pattern),
            Employee.last_name.ilike(pattern),
            Employee.department.ilike(pattern),
            Employee.position.ilike(pattern)
        ))
    rows = query.order_by(Employee.id.desc()).all()
    return jsonify({"success": True, "count": len(rows), "data": [e.to_dict() for e in rows]}), 200


@app.get("/api/employees/<int:employee_id>")
@jwt_required()
def api_get_employee(employee_id):
    employee = db.session.get(Employee, employee_id)
    if not employee:
        return jsonify({"success": False, "message": "ไม่พบข้อมูลพนักงาน"}), 404
    return jsonify({"success": True, "data": employee.to_dict()}), 200


@app.post("/api/employees")
@jwt_required()
def api_create_employee():
    values, error = parse_employee_payload(request.get_json(silent=True) or {})
    if error:
        return jsonify({"success": False, "message": error}), 400
    if Employee.query.filter_by(employee_code=values["employee_code"]).first():
        return jsonify({"success": False, "message": "รหัสพนักงานนี้มีอยู่แล้ว"}), 409
    employee = Employee(**values)
    db.session.add(employee)
    db.session.commit()
    return jsonify({"success": True, "message": "เพิ่มข้อมูลสำเร็จ", "data": employee.to_dict()}), 201


@app.put("/api/employees/<int:employee_id>")
@jwt_required()
def api_update_employee(employee_id):
    employee = db.session.get(Employee, employee_id)
    if not employee:
        return jsonify({"success": False, "message": "ไม่พบข้อมูลพนักงาน"}), 404
    values, error = parse_employee_payload(request.get_json(silent=True) or {})
    if error:
        return jsonify({"success": False, "message": error}), 400
    duplicate = Employee.query.filter(
        Employee.employee_code == values["employee_code"],
        Employee.id != employee_id
    ).first()
    if duplicate:
        return jsonify({"success": False, "message": "รหัสพนักงานซ้ำกับข้อมูลอื่น"}), 409
    for key, value in values.items():
        setattr(employee, key, value)
    db.session.commit()
    return jsonify({"success": True, "message": "แก้ไขข้อมูลสำเร็จ", "data": employee.to_dict()}), 200


@app.delete("/api/employees/<int:employee_id>")
@jwt_required()
def api_delete_employee(employee_id):
    employee = db.session.get(Employee, employee_id)
    if not employee:
        return jsonify({"success": False, "message": "ไม่พบข้อมูลพนักงาน"}), 404
    db.session.delete(employee)
    db.session.commit()
    return jsonify({"success": True, "message": "ลบข้อมูลสำเร็จ"}), 200


@app.errorhandler(404)
def not_found(_):
    if request.path.startswith("/api/"):
        return jsonify({"success": False, "message": "ไม่พบ endpoint"}), 404
    return "ไม่พบหน้าที่ต้องการ (404)", 404


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=True)
