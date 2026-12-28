import { useEffect, useRef, useState } from 'react'

type Doc = { id:string; title:string; content_html:string; owner_email:string; access:string; updated_at:string }
const USERS = ['sonam@demo','reviewer@demo','teammate@demo']
async function api(path:string, opts:RequestInit={}) {
  const r = await fetch(path, { headers:{'Content-Type':'application/json'}, ...opts })
  const data = await r.json().catch(()=>({}))
  if (!r.ok) throw new Error(data.detail || `Request failed (${r.status})`)
  return data
}
export default function App(){
  const [user,setUser]=useState('sonam@demo'); const [docs,setDocs]=useState<Doc[]>([])
  const [doc,setDoc]=useState<Doc|null>(null); const [title,setTitle]=useState('')
  const [msg,setMsg]=useState(''); const [err,setErr]=useState(''); const [shareEmail,setShareEmail]=useState('reviewer@demo')
  const [role,setRole]=useState('edit'); const editor=useRef<HTMLDivElement>(null)
  const load=async(u=user)=>{ try{ const d=await api(`/api/documents?user=${encodeURIComponent(u)}`); setDocs(d); setErr('') }catch(e:any){setErr(e.message)} }
  useEffect(()=>{ setDoc(null); load(user) },[user])
  const open=(d:Doc)=>{ setDoc(d); setTitle(d.title); setMsg(''); requestAnimationFrame(()=>{ if(editor.current) editor.current.innerHTML=d.content_html }) }
  const create=async()=>{ try{ const d=await api('/api/documents',{method:'POST',body:JSON.stringify({owner_email:user,title:'Untitled document',content_html:'<h1>Untitled</h1><p>Start writing…</p>'})}); await load(); open(d)}catch(e:any){setErr(e.message)} }
  const save=async()=>{ if(!doc) return; try{ const d=await api(`/api/documents/${doc.id}`,{method:'PUT',body:JSON.stringify({user_email:user,title,content_html:editor.current?.innerHTML||''})}); setDoc(d); setMsg('Saved ✓ '+new Date().toLocaleTimeString()); await load()}catch(e:any){setErr(e.message)} }
  const share=async()=>{ if(!doc) return; try{ await api(`/api/documents/${doc.id}/share`,{method:'POST',body:JSON.stringify({owner_email:user,email:shareEmail,role})}); setMsg(`Shared with ${shareEmail} (${role}) ✓`)}catch(e:any){setErr(e.message)} }
  const upload=async(f:File)=>{ const fd=new FormData(); fd.append('owner_email',user); fd.append('file',f)
    try{ const r=await fetch('/api/documents/upload',{method:'POST',body:fd}); const d=await r.json(); if(!r.ok) throw new Error(d.detail||'Upload failed'); await load(); open(d); setMsg('Uploaded and converted to editable document ✓')}catch(e:any){setErr(e.message)} }
  const cmd=(c:string,v?:string)=>{ document.execCommand(c,false,v); editor.current?.focus() }
  const owned=docs.filter(d=>d.access==='owner'), shared=docs.filter(d=>d.access!=='owner')
  const readOnly=doc?.access==='view'
  const list=(items:Doc[],label:string)=>(<><h3>{label}</h3>{items.length?items.map(d=>(
    <button key={d.id} className={doc?.id===d.id?'doc active':'doc'} onClick={()=>open(d)}>
      <b>{d.title}</b><small>{d.access} · owner {d.owner_email}</small></button>)):<p className="muted">None yet</p>}</>)
  return <div className="shell">
    <aside>
      <div className="brand">◆ Ajaia Docs</div><p className="muted">Collaborative documents<br/>Sonam Giri · AI Data Engineer Intern</p>
      <label>Demo user (no password)</label>
      <select value={user} onChange={e=>setUser(e.target.value)}>{USERS.map(u=><option key={u}>{u}</option>)}</select>
      <button className="primary" onClick={create}>+ New document</button>
      <label className="upload">⬆ Upload .txt / .md / .docx
        <input type="file" accept=".txt,.md,.docx" hidden onChange={e=>e.target.files?.[0]&&upload(e.target.files[0])}/></label>
      {list(owned,'My documents')}{list(shared,'Shared with me')}
    </aside>
    <main>
      {err&&<div className="error">{err}</div>}{msg&&<div className="ok">{msg}</div>}
      {!doc?<div className="empty"><h1>Welcome to Ajaia Docs</h1><p>Create a document, upload a file, or open the seeded Welcome doc. Share with reviewer@demo, switch user (top-left), and see owned vs shared.</p></div>:
      <>
        <div className="top"><input className="title" value={title} disabled={readOnly} onChange={e=>setTitle(e.target.value)} aria-label="Document title"/>
        <span className="badge">{doc.access}</span><button className="primary" disabled={readOnly} onClick={save}>Save</button></div>
        <div className="toolbar">
          <button onClick={()=>cmd('bold')}><b>B</b></button><button onClick={()=>cmd('italic')}><i>I</i></button>
          <button onClick={()=>cmd('underline')}><u>U</u></button>
          <button onClick={()=>cmd('formatBlock','h1')}>H1</button><button onClick={()=>cmd('formatBlock','h2')}>H2</button>
          <button onClick={()=>cmd('formatBlock','p')}>Text</button>
          <button onClick={()=>cmd('insertUnorderedList')}>• List</button><button onClick={()=>cmd('insertOrderedList')}>1. List</button>
        </div>
        <div ref={editor} className="editor" contentEditable={!readOnly} suppressContentEditableWarning />
        {doc.access==='owner'&&<div className="share"><h3>Share document</h3>
          <select value={shareEmail} onChange={e=>setShareEmail(e.target.value)}>{USERS.filter(u=>u!==user).map(u=><option key={u}>{u}</option>)}</select>
          <select value={role} onChange={e=>setRole(e.target.value)}><option value="view">Can view</option><option value="edit">Can edit</option></select>
          <button className="primary" onClick={share}>Share</button></div>}
        {readOnly&&<p className="muted">View-only access — editing disabled.</p>}
      </>}
    </main></div>
}
