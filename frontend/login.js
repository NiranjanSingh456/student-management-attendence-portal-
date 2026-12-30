document.querySelector('#loginForm').onsubmit=async e=>{
 e.preventDefault()
 try{
  const response=await fetch('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(Object.fromEntries(new FormData(e.target)))})
  const result=await response.json()
  if(!response.ok) throw Error(typeof result.detail==='string'?result.detail:'Check email and password')
  sessionStorage.setItem('collegeToken',result.access_token)
  location.href='/portal.html'
 }catch(error){document.querySelector('#loginMessage').textContent=error.message}
}
