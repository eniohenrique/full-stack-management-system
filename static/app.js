'use strict';
const $ = id => document.getElementById(id);
let session = null, tickets = [];
const statuses = {open:'Aberto',in_progress:'Em andamento',closed:'Concluído'};
const priorities = {low:'Baixa',medium:'Média',high:'Alta'};
let messageTimer;
function message(text) {
  $('message').textContent = text;
  clearTimeout(messageTimer);
  messageTimer = setTimeout(() => $('message').textContent = '', 4500);
}
async function api(path, method='GET', data) {
  const headers = {'Content-Type':'application/json'};
  if (session) headers.Authorization = 'Bearer '+session.token;
  const res = await fetch('/api/'+path,{method,headers,body:data ? JSON.stringify(data):undefined});
  const payload = await res.json();
  if (!res.ok) {
    if (res.status===401 && session) showLogin();
    throw Error(typeof payload.detail==='string'?payload.detail:'Não foi possível concluir.');
  }
  return payload;
}
function showLogin() {
  session=null; tickets=[]; $('login').hidden=false; $('dashboard').hidden=true; $('logout').hidden=true;
}
function render() {
  $('total').textContent=tickets.length;
  for (const [id,status] of [['open','open'],['progress','in_progress'],['closed','closed']]) {
    $(id).textContent=tickets.filter(t=>t.status===status).length;
  }
  const shown=tickets.filter(t=>$('filter').value==='all'||t.status===$('filter').value);
  $('rows').replaceChildren(); $('empty').hidden=shown.length>0;
  for (const t of shown) {
    const row=document.createElement('tr');
    for (const value of [t.title,priorities[t.priority],statuses[t.status]]) {
      const td=document.createElement('td'); const span=document.createElement('span'); span.textContent=value;
      if(value!==t.title) span.className='pill '+(value===priorities[t.priority]?t.priority:t.status);
      td.append(span); row.append(td);
    }
    const actions=document.createElement('td');
    if(session.role==='admin'){
      const select=document.createElement('select'); select.setAttribute('aria-label','Alterar status de '+t.title);
      for(const [value,label] of Object.entries(statuses)){const option=document.createElement('option');option.value=value;option.textContent=label;select.append(option)}
      select.value=t.status;
      select.addEventListener('change',async()=>{try{await api('tickets/'+t.id,'PATCH',{status:select.value});await refresh();message('Status atualizado.')}catch(e){select.value=t.status;message(e.message)}});
      const del=document.createElement('button');del.className='danger';del.textContent='Excluir';del.addEventListener('click',async()=>{if(!confirm('Excluir este chamado?'))return;try{await api('tickets/'+t.id,'DELETE');await refresh();message('Chamado excluído.')}catch(e){message(e.message)}});
      actions.append(select,del);
    }else actions.textContent='Somente leitura';
    row.append(actions);$('rows').append(row);
  }
}
async function refresh(){tickets=await api('tickets');render()}
$('login-form').addEventListener('submit',async e=>{
  e.preventDefault();
  try{session=await api('login','POST',Object.fromEntries(new FormData(e.target)));e.target.reset();$('login').hidden=true;$('dashboard').hidden=false;$('logout').hidden=false;$('create').hidden=session.role!=='admin';$('role').textContent=session.role==='admin'?'ADMINISTRADOR':'VISUALIZADOR';await refresh()}catch(err){message(err.message)}
});
$('ticket-form').addEventListener('submit',async e=>{e.preventDefault();try{await api('tickets','POST',Object.fromEntries(new FormData(e.target)));e.target.reset();await refresh();message('Chamado criado.')}catch(err){message(err.message)}});
$('filter').addEventListener('change',render);
$('logout').addEventListener('click',async()=>{try{await api('logout','POST')}catch(err){message(err.message)}finally{showLogin()}});
