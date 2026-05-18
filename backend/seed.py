import uuid
from datetime import datetime, date, timedelta, timezone
from sqlalchemy import text
from app.core.database import SessionLocal, engine, Base
from app.core.security import hash_password
from app.models.user import User
from app.models.employee import Employee
from app.models.department import Department
from app.models.attendance import Attendance
from app.models.leave_request import LeaveRequest
from app.models.activity import Activity
from app.models.chat import ChatConversation, ChatMessage
from app.models.attrition import AttritionDataset, AttritionPrediction, AttritionAlert

def seed_data():
    db = SessionLocal()
    try:
        # 1. Reset Database (Full Schema Reset)
        print("Dropping and recreating all tables...")
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        db.commit()

        # 2. Create Departments
        print("Seeding departments...")
        depts = [
            {"name": "Engineering", "description": "Software development and infrastructure."},
            {"name": "Human Resources", "description": "Recruitment and employee relations."},
            {"name": "Marketing", "description": "Brand management and outreach."},
            {"name": "Sales", "description": "Revenue generation and client acquisition."},
            {"name": "Operations", "description": "Daily business operations and logistics."},
        ]
        
        dept_objects = {}
        for d in depts:
            dept = Department(name=d["name"], description=d["description"])
            db.add(dept)
            db.flush()
            dept_objects[d["name"]] = dept

        # 3. User & Employee Data
        print("Seeding users and employees...")
        users_to_create = [
            {"first_name": "Tony", "last_name": "Stark", "email": "tony@stark.com", "role": "admin", "password": "Admin@1234", "pos": "CEO & Founder", "dept": "Operations"},
            {"first_name": "Steve", "last_name": "Rogers", "email": "steve@avengers.com", "role": "hr", "password": "Manager@1234", "pos": "HR Director", "dept": "Human Resources"},
            {"first_name": "Jon", "last_name": "Snow", "email": "jon@nightswatch.com", "role": "employee", "password": "Employee@1234", "pos": "Software Engineer", "dept": "Engineering"},
            {"first_name": "Walter", "last_name": "White", "email": "walter@heisenberg.com", "role": "employee", "password": "Employee@1234", "pos": "Lead Architect", "dept": "Engineering"},
            {"first_name": "Jesse", "last_name": "Pinkman", "email": "jesse@pinkman.com", "role": "employee", "password": "Employee@1234", "pos": "Junior Developer", "dept": "Engineering"},
            {"first_name": "Leo", "last_name": "Dass", "email": "leo@dass.com", "role": "employee", "password": "Employee@1234", "pos": "Marketing Specialist", "dept": "Marketing"},
            {"first_name": "William", "last_name": "Butcher", "email": "butcher@theboys.com", "role": "employee", "password": "Employee@1234", "pos": "Sales Manager", "dept": "Sales"},
            {"first_name": "Dom", "last_name": "Toretto", "email": "dom@family.com", "role": "employee", "password": "Employee@1234", "pos": "Fleet Manager", "dept": "Operations"},
            {"first_name": "Harry", "last_name": "Potter", "email": "harry@hogwarts.com", "role": "employee", "password": "Employee@1234", "pos": "Security Specialist", "dept": "Operations"},
        ]

        employee_objects = []
        for i, u_data in enumerate(users_to_create):
            user = User(
                email=u_data["email"],
                password_hash=hash_password(u_data["password"]),
                first_name=u_data["first_name"],
                last_name=u_data["last_name"],
                role=u_data["role"],
                is_active=True
            )
            db.add(user)
            db.flush()
            
            emp = Employee(
                user_id=user.id,
                department_id=dept_objects[u_data["dept"]].id,
                employee_id=f"EMP-{(i+1):03}",
                position=u_data["pos"],
                join_date=date.today() - timedelta(days=365),
                status="active",
                salary=120000 if u_data["role"] == "admin" else (80000 if u_data["role"] == "hr" else 60000)
            )
            db.add(emp)
            db.flush()
            employee_objects.append(emp)

            # 4. Activity Logs
            act = Activity(
                user_id=user.id,
                action=f"Joined the system as {u_data['pos']}",
                entity_type="user",
                entity_id=user.id
            )
            db.add(act)

        # 5. Attendance (Present Today)
        print("Seeding attendance...")
        # Mark first 5 employees as present today
        for emp in employee_objects[:5]:
            att = Attendance(
                employee_id=emp.id,
                date=date.today(),
                check_in=(datetime.now(timezone.utc) - timedelta(hours=2)).time(),
                status="present"
            )
            db.add(att)

        # 6. Leave Requests (On Leave Today)
        print("Seeding leave requests...")
        # Mark next 2 employees as on leave today
        for emp in employee_objects[5:7]:
            leave = LeaveRequest(
                employee_id=emp.id,
                leave_type="casual",
                start_date=date.today() - timedelta(days=1),
                end_date=date.today() + timedelta(days=1),
                reason="Personal work",
                status="approved",
                approved_by=employee_objects[0].user_id # Approved by Tony Stark
            )
            db.add(leave)
            
            # Update employee status
            emp.status = "on_leave"

        db.commit()
        print("Master seeding completed successfully!")
    except Exception as e:
        print(f"Error seeding data: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_data()
