const form=document.getElementById("chat-form");
const input=document.getElementById("message-input");
const messages=document.getElementById("messages");
const welcome=document.getElementById("welcome");
const sendButton=document.getElementById("send-button");
const diagnosticButton=document.getElementById("diagnostic-button");
const diagnosticResult=document.getElementById("diagnostic-result");
const diagnosticDetails=document.getElementById("diagnostic-details");
const toast=document.getElementById("toast");
const sidebar=document.getElementById("sidebar");
const sidebarBackdrop=document.getElementById("sidebar-backdrop");
const mobileMenu=document.getElementById("mobile-menu");
function setSidebarOpen(open){
  sidebar.classList.toggle("open",open);
  sidebarBackdrop.classList.toggle("visible",open);
  mobileMenu.setAttribute("aria-expanded",String(open));
  mobileMenu.setAttribute("aria-label",open?"Fechar menu":"Abrir menu");
}
const conversationList=document.getElementById("conversation-list");
const heading=document.getElementById("chat-heading");
let conversationId=localStorage.getItem("home-intelligence-conversation")||null;
let accessPassword=sessionStorage.getItem("home-intelligence-access")||"";
async function apiFetch(url,options={}){
  if(!accessPassword){
    accessPassword=window.prompt("Digite a senha privada da Home Intelligence:")||"";
    if(!accessPassword)throw new Error("Acesso cancelado.");
    sessionStorage.setItem("home-intelligence-access",accessPassword);
  }
  const headers={...(options.headers||{}),"X-Home-Password":accessPassword};
  const response=await fetch(url,{...options,headers});
  if(response.status===401){
    sessionStorage.removeItem("home-intelligence-access");accessPassword="";
    throw new Error("Senha incorreta. Atualize a página para tentar novamente.");
  }
  return response;
}

function notify(text){toast.textContent=text;toast.classList.add("show");setTimeout(()=>toast.classList.remove("show"),2600)}
function addMessage(role,text){
  welcome.hidden=true;
  const row=document.createElement("div");row.className="message "+role;
  const avatar=document.createElement("div");avatar.className="avatar";avatar.textContent=role==="user"?"Você":"Hi";
  const bubble=document.createElement("div");bubble.className="bubble";bubble.textContent=text;
  row.append(avatar,bubble);messages.append(row);row.scrollIntoView({behavior:"smooth",block:"end"});return bubble;
}
function setBusy(busy){sendButton.disabled=busy;input.disabled=busy;sendButton.textContent=busy?"…":"↑"}
function showWelcome(){messages.replaceChildren();welcome.hidden=false;heading.textContent="Assistente"}
function startNewChat(){
  conversationId=null;localStorage.removeItem("home-intelligence-conversation");
  showWelcome();renderConversationList();setSidebarOpen(false);input.focus();
}
async function loadConversation(id){
  try{
    const response=await apiFetch("/api/conversations/"+encodeURIComponent(id));
    if(!response.ok)throw new Error("Conversa não encontrada.");
    const data=await response.json();
    conversationId=data.conversation_id;
    localStorage.setItem("home-intelligence-conversation",conversationId);
    messages.replaceChildren();welcome.hidden=true;
    for(const item of data.messages)addMessage(item.role,item.content);
    const selected=[...conversationList.querySelectorAll("[data-id]")].find(el=>el.dataset.id===conversationId);
    heading.textContent=selected?.dataset.title||"Conversa";
    setSidebarOpen(false);
    renderConversationList();
  }catch(error){
    localStorage.removeItem("home-intelligence-conversation");conversationId=null;showWelcome();
    notify("Não foi possível abrir essa conversa.");
  }
}
async function renderConversationList(){
  try{
    const response=await apiFetch("/api/conversations");
    if(!response.ok)throw new Error("Falha ao carregar conversas");
    const data=await response.json();conversationList.replaceChildren();
    if(!data.conversations.length){
      const empty=document.createElement("div");empty.className="conversation-empty";empty.textContent="Suas conversas aparecerão aqui.";conversationList.append(empty);return;
    }
    for(const item of data.conversations){
      const button=document.createElement("button");button.type="button";button.className="conversation-item"+(item.conversation_id===conversationId?" selected":"");
      button.dataset.id=item.conversation_id;button.dataset.title=item.title;
      const label=document.createElement("span");label.textContent=item.title;
      button.append(label);button.addEventListener("click",()=>loadConversation(item.conversation_id));conversationList.append(button);
    }
  }catch(error){conversationList.textContent="Não foi possível carregar as conversas."}
}
async function sendMessage(text){
  const message=text.trim();if(!message)return;
  addMessage("user",message);input.value="";input.style.height="auto";setBusy(true);
  const pending=addMessage("assistant","Pensando…");
  try{
    const response=await apiFetch("/api/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message,conversation_id:conversationId})});
    const data=await response.json();if(!response.ok)throw new Error(data.detail||"Não foi possível enviar a mensagem.");
    conversationId=data.conversation_id;localStorage.setItem("home-intelligence-conversation",conversationId);
    pending.textContent=data.reply;heading.textContent=message.slice(0,45);
    await renderConversationList();
  }catch(error){pending.textContent=error.message;notify("Não foi possível conectar à IA.")}
  finally{setBusy(false);input.focus()}
}
form.addEventListener("submit",event=>{event.preventDefault();sendMessage(input.value)});
input.addEventListener("input",()=>{input.style.height="auto";input.style.height=Math.min(input.scrollHeight,140)+"px"});
input.addEventListener("keydown",event=>{if(event.key==="Enter"&&!event.shiftKey){event.preventDefault();form.requestSubmit()}});
document.querySelectorAll(".suggestion").forEach(button=>button.addEventListener("click",()=>sendMessage(button.dataset.prompt)));
document.getElementById("new-chat").addEventListener("click",startNewChat);
mobileMenu.addEventListener("click",()=>setSidebarOpen(!sidebar.classList.contains("open")));
sidebarBackdrop.addEventListener("click",()=>setSidebarOpen(false));
document.addEventListener("keydown",event=>{if(event.key==="Escape"&&sidebar.classList.contains("open"))setSidebarOpen(false)});
diagnosticButton.addEventListener("click",async()=>{
  diagnosticButton.disabled=true;diagnosticButton.textContent="Testando…";
  diagnosticResult.hidden=false;
  diagnosticDetails.textContent="Executando teste real com a Groq…";
  try{
    const response=await apiFetch("/api/diagnostics/ai");
    const data=await response.json();
    if(!response.ok)throw new Error(data.detail||"Não foi possível executar o diagnóstico.");
    const lines=[
      "Resultado: "+(data.ok?"SUCESSO":"FALHA"),
      "Código: "+(data.code||"NÃO INFORMADO"),
      "Detalhe: "+(data.message||"Sem descrição"),
      data.error_type?"Tipo técnico: "+data.error_type:null,
      data.cause_type?"Causa interna: "+data.cause_type:null,
      data.cause_message?"Detalhe interno: "+data.cause_message:null,
      data.http_status?"HTTP: "+data.http_status:null,
      data.model?"Modelo: "+data.model:null,
      Number.isFinite(data.latency_ms)?"Tempo: "+data.latency_ms+" ms":null
    ].filter(Boolean);
    diagnosticDetails.textContent=lines.join("\n");
    diagnosticResult.classList.toggle("failed",!data.ok);
    diagnosticResult.classList.toggle("succeeded",!!data.ok);
    diagnosticResult.scrollIntoView({behavior:"smooth",block:"nearest"});
  }catch(error){
    diagnosticResult.classList.add("failed");
    diagnosticDetails.textContent="Não foi possível executar o diagnóstico.\nDetalhe: "+(error.message||"Erro desconhecido");
  }
  finally{diagnosticButton.disabled=false;diagnosticButton.textContent="Testar conexão com IA"}
});

(async()=>{
  await renderConversationList();
  if(conversationId)await loadConversation(conversationId);
})();
