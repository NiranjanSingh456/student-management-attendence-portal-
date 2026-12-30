const $=id=>document.getElementById(id), view=$('view'), dialog=document.querySelector('dialog')
let d,admin,page='Reports',csvRows=[]
const esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const btn=(label,action,on=false)=>`<button type="button" class="${on?'active':''}" onclick="${action}">${label}</button>`
const table=(heads,rows)=>`<div class="card"><table><thead><tr>${heads.map(h=>'<th>'+esc(h)+'</th>').join('')}</tr></thead><tbody>${rows.map(r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')}</tbody></table>${rows.length?'':'<p>No matching records.</p>'}</div>`
const statuses=['PRESENT','ABSENT','LATE','ON_LEAVE']
function logout(){sessionStorage.removeItem('collegeToken');location.replace('/')}
async function api(path,data,method='POST'){
 const r=await fetch('/api/'+path,{method:data?method:'GET',headers:{Authorization:'Bearer '+sessionStorage.getItem('collegeToken'),'Content-Type':'application/json'},body:JSON.stringify(data)})
 if(r.status===401){logout();throw Error('Sign in again')}
 const body=await r.json()
 if(!r.ok)throw Error(Array.isArray(body.detail)?body.detail.map(e=>e.loc.join('.')+': '+e.msg).join('\n'):body.detail||'Request failed')
 return body
}
window.onunhandledrejection=e=>{e.preventDefault();alert(e.reason.message)}
async function load(){
 if(!sessionStorage.getItem('collegeToken'))return logout()
 d=await api('portal')
 admin=['super_admin','college_admin'].includes(d.role)
 $('user').textContent=d.name+' · '+d.role.replace('_',' ')
 draw(page)
}
function draw(tab){ view.oninput=null;
 page=tab
 const tabs=['Reports','History']
 if(d.role!=='student')tabs.push('Mark attendance','Students','Faculty','Academics')
 if(admin)tabs.push('Accounts')
 $('nav').innerHTML=tabs.map(x=>btn(x,"draw('"+x+"')",x===page)).join('')
 if(['Reports','History'].includes(page))reports()
 else if(page==='Mark attendance')mark()
 else if(page==='Accounts')accounts()
 else directory(page==='Academics'?'departments':page.toLowerCase())
}
const lookup=(key,id)=>d[key].find(x=>x.id==id)||{}
function name(key,x){
 if(!x.id)return '—'
 switch(key){
 case 'students':return x.admission_number+' · '+x.first_name+' '+x.last_name
 case 'faculty':return x.employee_id+' · '+x.first_name+' '+x.last_name
 case 'courses':return x.course_name
 case 'sections':return x.section_name+' / '+name('semesters',lookup('semesters',x.semester_id))
 case 'semesters':return lookup('courses',x.course_id).course_code+' · Sem '+x.semester_number+' · '+lookup('academic-years',x.academic_year_id).name
 case 'subjects':return x.subject_code+' · '+x.subject_name
 case 'faculty-subjects':return name('faculty',lookup('faculty',x.faculty_id))+' / '+name('subjects',lookup('subjects',x.subject_id))
 default:return x.name
 }
}
const label=(k,id)=>name(k,lookup(k,id))
const opts=(k,items=d[k],selected)=>items.map(x=>`<option value="${x.id}" ${x.id==selected?'selected':''}>${esc(name(k,x))}</option>`).join('')
const statusOptions=s=>statuses.map(x=>`<option ${x===s?'selected':''}>${x}</option>`).join('')
function reports(){
 view.innerHTML=`<div class="filters"><label>Student<input id="search" type="search" placeholder="Name or admission no."></label><label>Subject<select id="sub"><option value="">All subjects</option>${opts('subjects')}</select></label><label>From<input id="from" type="date"></label><label>Through<input id="to" type="date"></label>${btn('CSV','download()')} ${btn('Print','window.print()')}</div>
 <p>Minimum ${d.threshold}%. Late counts as attended. Approved leave is excluded.</p><div id="out"></div>`
 view.oninput=update
 update()
 function update(){
 const matches=s=>name('students',s).toLowerCase().includes($('search').value.toLowerCase())
 const records=d.history.filter(r=>matches(lookup('students',r.student))&&(!$('sub').value||r.subject==$('sub').value)&&(!$('from').value||r.date>=$('from').value)&&(!$('to').value||r.date<=$('to').value))
 if(page==='History'){
 const h=['Date','Period','Subject','Student','Status']
 const rows=records.map(r=>[r.date,r.period,label('subjects',r.subject),label('students',r.student),r.status])
 csvRows=[h,...rows]
 const allow=admin||d.role==='hod'
 $('out').innerHTML=table(allow?[...h,'Correction']:h,rows.map((r,i)=>allow?[...r.map(esc),btn('Correct','correct('+records[i].id+')')]:r.map(esc)))
 return
 }
 const rows=d.students.filter(matches).map(s=>{
 const list=records.filter(r=>r.student===s.id)
 const [p,a,l,v]=statuses.map(x=>list.filter(r=>r.status===x).length)
 const total=p+a+l,pct=total?Math.round((p+l)*10000/total)/100:0
 return [name('students',s),p,a,l,v,total?pct+'%':'—',!total?'No data':pct<d.threshold?'Low':'Eligible']
 })
 const h=['Student','Present','Absent','Late','Leave','Attendance','Standing']
 csvRows=[h,...rows]
 $('out').innerHTML='<div class="stats">'+[['Students',rows.length],['Eligible',rows.filter(r=>r[6]==='Eligible').length],['Below minimum',rows.filter(r=>r[6]==='Low').length]].map(([l,n])=>`<article class="card">${l}<b>${n}</b></article>`).join('')+'</div>'+table(h,rows.map(r=>[...r.slice(0,6).map(esc),`<b class="${r[6]==='Low'?'warn':''}">${r[6]}</b>`]))
 }
}
function download(){
 const quote=x=>'"'+String(x).replace(/^\s*[=+@-]/,"'$&").replaceAll('"','""')+'"'
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob(['\ufeff'+csvRows.map(r=>r.map(quote).join(',')).join('\r\n')],{type:'text/csv'}))
 a.download=page+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}

function mark(){
 const items=d['faculty-subjects'].filter(x=>x.is_active&&(admin||d.role==='hod'||lookup('faculty',x.faculty_id).user_id===d.uid))
 const today=new Date(Date.now()+19800000).toISOString().slice(0,10)
 view.innerHTML=`<form id="roll"><div class="filters"><label>Faculty / subject<select required id="assignment">${opts('faculty-subjects',items)}</select></label><label>Section<select required id="section"></select></label><label>Date<input required type="date" id="day" value="${today}" max="${today}"></label><label>Period<input id="period" type="number" min="1" max="12" value="1" required></label></div><div id="roster"></div></form>`
 function roster(){
 const people=d.students.filter(s=>s.is_active&&s.section_id===$('section').value*1)
 $('roster').innerHTML=people.length?table(['Student','Status'],people.map(s=>[esc(name('students',s)),`<select required name="${s.id}" aria-label="Status for ${esc(s.admission_number)}"><option value="">Choose status</option>${statusOptions()}</select>`]))+'<p><button class="active">Save attendance</button></p>':'<p>No active class list. Check the faculty assignment and section.</p>'
 }
 $('section').onchange=roster
 $('assignment').onchange=()=>{
 const item=lookup('faculty-subjects',$('assignment').value)
 const sem=lookup('subjects',item.subject_id).semester_id
 $('section').innerHTML=opts('sections',d.sections.filter(s=>s.is_active&&s.semester_id===sem))
 roster()
 }
 $('assignment').onchange()
 $('roll').onsubmit=async e=>{
 e.preventDefault()
 const x=lookup('faculty-subjects',$('assignment').value)
 const records=Array.from(new FormData(e.target),([id,status])=>({student_id:+id,status}))
 await api('attendance/mark',{faculty_id:x.faculty_id,subject_id:x.subject_id,semester_id:lookup('subjects',x.subject_id).semester_id,section_id:+$('section').value,period_number:+$('period').value,attendance_date:$('day').value,records})
 page='History';await load()
 }
}
function modal(title,fields,save){
 const f=$('edit')
 f.innerHTML='<h2>'+esc(title)+'</h2>'+fields+'<button class="active">Save</button> '+btn('Cancel','dialog.close()')
 f.onsubmit=async e=>{
 e.preventDefault()
 const payload=Object.fromEntries(new FormData(f))
 await save(payload)
 dialog.close()
 await load()
 }
 dialog.showModal()
}
function correct(id){
 const r=d.history.find(x=>x.id===id)
 modal(label('students',r.student),`<label>Status<select name="status">${statusOptions(r.status)}</select></label><label>Reason<input name="reason" minlength="2" required maxlength="200"></label>`,x=>api('correct/'+id,x,'PUT'))
}
const fields={
 departments:'department_code name',
 courses:'department_id course_code course_name duration_years',
 'academic-years':'name start_date end_date',
 semesters:'course_id academic_year_id semester_number start_date end_date',
 sections:'semester_id section_name capacity',
 subjects:'semester_id subject_code subject_name credits',
 'faculty-subjects':'faculty_id subject_id',
 students:'admission_number first_name last_name phone parent_name parent_phone course_id academic_year_id semester_id section_id admission_date',
 faculty:'employee_id first_name last_name email phone department_id designation joining_date'
}
const refs={department_id:'departments',course_id:'courses',academic_year_id:'academic-years',semester_id:'semesters',section_id:'sections',faculty_id:'faculty',subject_id:'subjects'}
function directory(k){
 const academic=page==='Academics'
 const keys=fields[k].split(' ')
 view.innerHTML=(academic?'<nav>'+Object.keys(fields).slice(0,7).map(x=>btn(x.replaceAll('-',' '),"directory('"+x+"')",k===x)).join('')+'</nav>':'')+
 `<div class="row"><input type="search" id="find" placeholder="Search records" aria-label="Search records">${admin?btn('+ Add record',"record('"+k+"')",true):''}</div><div id="grid"></div>`
 $('find').oninput=()=>{
 const list=d[k].filter(x=>name(k,x).toLowerCase().includes($('find').value.trim().toLowerCase()))
 const edit=admin&&k!=='faculty-subjects'
 $('grid').innerHTML=table([...keys.map(x=>x.replaceAll('_',' ')),...(edit?['Action']:[])],list.map(x=>[...keys.map(f=>esc(refs[f]?label(refs[f],x[f]):x[f])),...(edit?[btn('Edit',"record('"+k+"',"+x.id+")")]:[])]))
 }
 $('find').oninput()
}
function record(k,id){
 const item=lookup(k,id)
 const keys=fields[k].split(' ').filter(f=>!id||(!['employee_id','admission_number'].includes(f)&&!(k==='semesters'&&f==='course_id')&&!(['subjects','sections'].includes(k)&&f==='semester_id')))
 modal((id?'Edit ':'Add ')+k,keys.map(f=>{
 const type=f.includes('date')?'date':f==='email'?'email':['capacity','credits','semester_number','duration_years'].includes(f)?'number':'text'
 const input=refs[f]?`<select required name="${f}">${opts(refs[f],d[refs[f]],item[f])}</select>`:`<input required type="${type}" name="${f}" value="${esc(item[f])}">`
 return '<label>'+f.replaceAll('_',' ')+input+'</label>'
 }).join(''),async data=>{
 if(k==='faculty-subjects')await api(k+'/?'+new URLSearchParams(data),{})
 else await api(k+'/'+(id||''),data,id?'PUT':'POST')
 })
}
function accounts(){
 view.innerHTML='<h2>Link a login to an existing profile</h2><p>Create the student or faculty record first. Each profile can have one login.</p>'+btn('Student login',"linkUser('student')")+' '+btn('Faculty login',"linkUser('faculty')")
}
function linkUser(kind){
 const k=kind==='student'?'students':'faculty'
 const items=d[k].filter(x=>!x.user_id&&x.is_active)
 if(!items.length)return alert('No unlinked profiles available')
 modal('New '+kind+' login',`<label>Profile<select name="profile">${opts(k,items)}</select></label><label>Email<input type="email" required name="email"></label><label>Password<input type="password" required minlength="8" maxlength="100" name="password"></label>`,data=>api('accounts',{...data,kind}))
}
load()


