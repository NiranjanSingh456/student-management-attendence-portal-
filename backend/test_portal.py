"""Run from backend with python test_portal.py. Uses an isolated SQLite file."""
import asyncio,json,os,tempfile
from pathlib import Path
from datetime import date,timedelta
with tempfile.NamedTemporaryFile(dir='.',suffix='.db',delete=False) as f:
    os.environ['DATABASE_URL']='sqlite:///'+f.name
import main
async def call(path,token='',data=None,expected=200,method=None):
    print(path,flush=True)
    body=json.dumps(data).encode() if data is not None else b''
    messages=[]
    async def receive():
        await asyncio.sleep(0)
        return dict(type='http.request',body=body,more_body=False)
    async def send(message):
        messages.append(message)
    headers=[(b'content-type',b'application/json')]
    if token:
        headers.append((b'authorization',('Bearer '+token).encode()))
    url,_,query=path.partition('?')
    await main.app(dict(type='http',asgi={'version':'3.0','spec_version':'2.4'},http_version='1.1',
        method=method or ('POST' if data is not None else 'GET'),path=url,raw_path=url.encode(),
        headers=headers,scheme='http',query_string=query.encode(),root_path='',client=('127.0.0.1',1234),
        server=('localhost',8001)),receive,send)
    payload=b''.join(m.get('body',b'') for m in messages)
    assert messages[0]['status']==expected,(path,messages[0]['status'],payload[:350])
    return json.loads(payload) if path.startswith('/api/') else payload

async def run():
    assert b'loginForm' in await call('/')
    tokens={}
    for role in ['admin','hod','faculty','student']:
        tokens[role]=(await call('/api/auth/login',data=dict(email=role+'@example.com',password='Team1Demo!')))['access_token']
    a,s,t=tokens['admin'],tokens['student'],tokens['faculty']
    portal='/api/portal'
    assert len((await call(portal,s))['students'])==1
    assert len((await call(portal,a))['history'])==16
    assert (await call('/api/attendance/students/1/summary',t))['attendance_percentage']==75
    assert (await call('/api/attendance/students/4/summary',t))['attendance_percentage']==100
    body=dict(subject_id=1,faculty_id=1,semester_id=1,section_id=1,attendance_date=date.today().isoformat(),
              period_number=1,records=[dict(student_id=i,status='PRESENT') for i in range(1,5)])
    mark='/api/attendance/mark'
    await call(mark,s,body,403)
    await call(mark,t,{**body,'records':body['records'][:2]},400)
    await call(mark,t,{**body,'attendance_date':str(date.today()+timedelta(days=2))},400)
    result=await call(mark,t,body,201)
    assert len(result['records'])==4
    await call(mark,t,body,409)
    assert len((await call(portal,s))['history'])==5
    assert len((await call('/api/attendance/sessions',t))[0]['records'])==4
    path='/api/correct/'+str(result['records'][0]['id'])
    fix=dict(status='ABSENT',reason='Test correction')
    await call(path,s,fix,403,'PUT')
    await call(path,tokens['hod'],fix,200,'PUT')
    assert (await call('/api/attendance/students/1/summary',a))['attendance_percentage']==60
    await call('/api/departments/',a,dict(department_code='EC',name='Electronics'),201)
    student=dict(first_name='Test',last_name='Student',phone='0000000000',parent_phone='0000000000',parent_name='Guardian',
        course_id=1,section_id=1,semester_id=1,academic_year_id=1,admission_number='NEW1',admission_date=str(date.today()))
    added=await call('/api/students/',a,student,201)
    await call('/api/students/'+str(added['id']),a,dict(first_name='New'),200,'PUT')
    await call('/api/accounts',a,dict(kind='student',profile=added['id'],email='new@example.com',password='Practice123'))
    await call('/api/attendance/reports/overview',a)
    await call('/api/attendance/reports/low-attendance',a)
    await call('/api/subjects/',a,dict(semester_id=1,subject_code='CS103',subject_name='Testing',credits=2),201)
    await call('/api/faculty-subjects/?faculty_id=1&subject_id=3',a,{},201)
    assert b'portal.js' in await call('/portal.html')
    print('All portal integration checks passed.')
try:
    asyncio.run(run())
finally:
    main.engine.dispose()
    os.unlink(f.name)


