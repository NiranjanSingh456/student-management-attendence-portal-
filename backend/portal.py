"""Classroom fixtures and role-specific data for the integrated frontend."""
from datetime import date,timedelta
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel,EmailStr,Field
from database import SessionLocal,get_db
from models import (User,Role,Department,Course,AcademicYear,Semester,Section,Subject,
    Student,Faculty,FacultySubject,AttendanceSession,AttendanceRecord)
from services.auth_service import hash_password,get_current_user,require_roles
from config import settings

router=APIRouter(prefix='/api')
def seed():
    with SessionLocal() as db:
        if db.query(User).first():
            return
        def add(model,**kw):
            obj=model(**kw)
            db.add(obj)
            db.flush()
            return obj.id
        users={}
        for login,role in [('admin','college_admin'),('hod','hod'),('faculty','faculty'),('student','student')]:
            users[login]=add(User,name=login.title(),email=login+'@example.com',role_id=add(Role,name=role),
                password_hash=hash_password('Team1Demo!'))
        today=date.today()
        dep=add(Department,department_code='CSE',name='Computer Science')
        course=add(Course,department_id=dep,course_code='BTCS',course_name='B.Tech CSE',duration_years=4)
        dates=dict(start_date=today-timedelta(days=90),end_date=today+timedelta(days=90))
        year=add(AcademicYear,name='Demo year',is_current=True,**dates)
        sem=add(Semester,course_id=course,academic_year_id=year,semester_number=1,**dates)
        sec=add(Section,semester_id=sem,section_name='A',capacity=60)
        fac=add(Faculty,user_id=users['faculty'],employee_id='FAC01',first_name='Ravi',last_name='Das',
            phone='0000000000',email='faculty@example.com',department_id=dep,designation='Lecturer',joining_date=dates['start_date'])
        subjects=[]
        for code,name in [('CS101','Python'),('CS102','Databases')]:
            sub=add(Subject,semester_id=sem,subject_code=code,subject_name=name,credits=4)
            subjects.append(sub)
            add(FacultySubject,faculty_id=fac,subject_id=sub)
        for i,name in enumerate(['Asha','Nikhil','Meera','Arun']):
            add(Student,user_id=users['student'] if not i else None,first_name=name,last_name='Rao',
                admission_number='CSE00'+str(i+1),phone='0000000000',parent_name='Demo Guardian',parent_phone='0000000000',
                course_id=course,semester_id=sem,section_id=sec,academic_year_id=year,admission_date=dates['start_date'])
        for i in range(4):
            sid=add(AttendanceSession,subject_id=subjects[i%2],faculty_id=fac,semester_id=sem,section_id=sec,
                attendance_date=today-timedelta(days=4-i),period_number=1)
            for student,pattern in zip(db.query(Student).order_by(Student.id),['PPLA','PAPA','PPPP','POPP']):
                add(AttendanceRecord,student_id=student.id,session_id=sid,status=dict(P='PRESENT',A='ABSENT',L='LATE',O='ON_LEAVE')[pattern[i]])
        db.commit()

@router.get('/portal')
def portal(db:Session=Depends(get_db),user=Depends(get_current_user)):
    personal=user.role.name=='student'
    if not personal and user.role.name not in ['faculty','college_admin','hod','super_admin']:
        raise HTTPException(403)
    def data(cls,fields=None):
        result=[]
        for obj in db.query(cls).order_by(cls.id):
            if personal and cls==Student and obj.user_id!=user.id:
                continue
            keys=fields or cls.__table__.columns.keys()
            result.append({k:getattr(obj,k) for k in keys})
        return result
    students=data(Student,['id','admission_number','first_name','last_name','section_id'] if personal else None)
    query=db.query(AttendanceRecord,AttendanceSession).join(AttendanceSession,AttendanceSession.id==AttendanceRecord.session_id)
    if personal:
        query=query.filter(AttendanceRecord.student_id.in_([s['id'] for s in students]))
    history=[dict(id=r.id,student=r.student_id,status=r.status,date=s.attendance_date,period=s.period_number,
                  subject=s.subject_id,section=s.section_id,faculty=s.faculty_id)
             for r,s in query.order_by(AttendanceSession.attendance_date.desc(),AttendanceSession.period_number.desc())]
    result={'role':user.role.name,'name':user.name,'uid':user.id,'threshold':settings.DEFAULT_ATTENDANCE_THRESHOLD,
        'students':students,'history':history,'subjects':data(Subject),'sections':data(Section),
        'semesters':data(Semester),'courses':data(Course),'academic-years':data(AcademicYear)}
    if not personal:
        result.update(departments=data(Department),faculty=data(Faculty))
        result['faculty-subjects']=data(FacultySubject)
    return result

class Account(BaseModel):
    kind:str
    profile:int
    email:EmailStr
    password:str=Field(min_length=8,max_length=100)

@router.post('/accounts')
def account(body:Account,db:Session=Depends(get_db),admin=Depends(require_roles('college_admin','super_admin'))):
    model={'student':Student,'faculty':Faculty}.get(body.kind)
    if not model:
        raise HTTPException(400,'Choose student or faculty')
    p=db.get(model,body.profile)
    if not p or p.user_id or db.query(User).filter_by(email=body.email).first():
        raise HTTPException(409,'Profile already linked or email taken')
    u=User(name=p.first_name+' '+p.last_name,email=body.email,password_hash=hash_password(body.password),
           role=db.query(Role).filter_by(name=body.kind).one())
    db.add(u)
    db.flush()
    p.user_id=u.id
    db.commit()
    return {'ok':True}

class Correction(BaseModel):
    status:str
    reason:str=Field(min_length=2,max_length=200)

@router.put('/correct/{rid}')
def correct(rid:int,body:Correction,db:Session=Depends(get_db),user=Depends(require_roles('college_admin','super_admin','hod'))):
    r=db.get(AttendanceRecord,rid)
    if not r or body.status not in ['PRESENT','ABSENT','ON_LEAVE','LATE']:
        raise HTTPException(400,'Invalid record or status')
    r.remarks=f'{r.remarks or ""} | {user.name}: {r.status} to {body.status}: {body.reason}'
    r.status=body.status
    db.commit()
    return {'ok':True}
