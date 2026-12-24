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
  showWelcome();renderConversationList();setSidebarOpen(false);showSection("assistant");input.focus();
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
    showSection("assistant");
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


// Home dashboard: reads only real Home Assistant data.
const homeDashboard=document.getElementById("home-dashboard");
const chatArea=document.getElementById("chat-area");
const pageEyebrow=document.getElementById("page-eyebrow");
const navOverview=document.getElementById("nav-overview");
const navDevices=document.getElementById("nav-devices");
const navShopping=document.getElementById("nav-shopping");
const devicePanel=document.getElementById("device-panel");
const shoppingPanel=document.getElementById("shopping-panel");
const composerWrap=document.getElementById("composer-wrap");
const navAssistant=document.getElementById("nav-assistant");
const refreshDevices=document.getElementById("refresh-devices");
const connectionTitle=document.getElementById("connection-title");
const connectionDescription=document.getElementById("connection-description");
const connectionIndicator=document.getElementById("connection-indicator");
const deviceCount=document.getElementById("device-count");
const integrationState=document.getElementById("integration-state");
const deviceCountLabel=document.getElementById("device-count-label");
const deviceGroups=document.getElementById("device-groups");

function showSection(section){
  const isChat=section==="assistant";
  homeDashboard.hidden=isChat;
  chatArea.hidden=!isChat;
  composerWrap.hidden=!isChat;
  devicePanel.hidden=section==="shopping";
  shoppingPanel.hidden=section!=="shopping";
  diagnosticButton.hidden=!isChat;
  pageEyebrow.textContent=isChat?"HOME / ASSISTENTE":section==="shopping"?"HOME / LISTA DE COMPRAS":"HOME / "+(section==="devices"?"DISPOSITIVOS":"VISÃO GERAL");
  heading.textContent=isChat?"Assistente":section==="devices"?"Dispositivos":section==="shopping"?"Lista de compras":"Sua casa";
  navOverview.classList.toggle("active",section==="overview");
  navDevices.classList.toggle("active",section==="devices");
  navShopping.classList.toggle("active",section==="shopping");
  navAssistant.classList.toggle("active",isChat);
  if(section==="shopping")loadShoppingList();
  else if(!isChat)loadHomeDevices();
  else input.focus();
}
navOverview.addEventListener("click",()=>{showSection("overview");setSidebarOpen(false)});
navDevices.addEventListener("click",()=>{showSection("devices");setSidebarOpen(false)});
navShopping.addEventListener("click",()=>{showSection("shopping");setSidebarOpen(false)});
navAssistant.addEventListener("click",()=>{showSection("assistant");setSidebarOpen(false)});
refreshDevices.addEventListener("click",loadHomeDevices);

const domainLabels={light:"Iluminação",fan:"Ventilação",media_player:"TVs e entretenimento"};
const stateLabels={on:"Ligado",off:"Desligado",unavailable:"Indisponível",unknown:"Estado desconhecido",playing:"Reproduzindo",paused:"Pausado",idle:"Em espera",standby:"Em espera"};
function renderDeviceGroups(devices){
  deviceGroups.replaceChildren();
  if(!devices.length){
    const empty=document.createElement("div");empty.className="device-empty";
    empty.innerHTML="<strong>Nenhum dispositivo encontrado</strong><p>Quando o Home Assistant estiver conectado e descobrir aparelhos compatíveis, eles aparecerão aqui. Nenhum dispositivo foi cadastrado manualmente.</p>";
    deviceGroups.append(empty);deviceCountLabel.textContent="0 encontrados";return;
  }
  const groups=new Map();
  for(const device of devices){if(!groups.has(device.domain))groups.set(device.domain,[]);groups.get(device.domain).push(device)}
  for(const [domain,items] of groups){
    const section=document.createElement("section");section.className="device-group";
    const title=document.createElement("h4");title.textContent=domainLabels[domain]||domain;section.append(title);
    const grid=document.createElement("div");grid.className="device-grid";
    for(const device of items){
      const card=document.createElement("article");card.className="device-card";
      const icon=document.createElement("div");icon.className="device-icon";icon.textContent=domain==="light"?"✦":domain==="fan"?"◌":"▣";
      const info=document.createElement("div");info.className="device-info";
      const name=document.createElement("strong");name.textContent=device.name||device.entity_id;
      const state=document.createElement("span");state.className="device-state";state.textContent=stateLabels[device.state]||device.state||"Desconhecido";
      info.append(name,state);card.append(icon,info);grid.append(card);
    }
    section.append(grid);deviceGroups.append(section);
  }
  deviceCountLabel.textContent=devices.length+" encontrados";
}
async function loadHomeDevices(){
  refreshDevices.disabled=true;refreshDevices.textContent="Atualizando…";
  connectionTitle.textContent="Verificando conexão…";
  connectionDescription.textContent="Consultando o Home Assistant.";
  connectionIndicator.className="connection-indicator";
  try{
    const statusResponse=await apiFetch("/api/home/status");
    const status=await statusResponse.json();
    if(!statusResponse.ok)throw new Error(status.detail||"Falha ao consultar a conexão.");
    integrationState.textContent=status.reachable?"Conectado":status.configured?"Sem conexão":"Não configurado";
    if(status.reachable){
      connectionTitle.textContent="Home Assistant conectado";
      connectionDescription.textContent="A integração respondeu. A lista abaixo mostra os dispositivos compatíveis encontrados.";
      connectionIndicator.classList.add("connected");
    }else if(!status.configured){
      connectionTitle.textContent="Home Assistant ainda não configurado";
      connectionDescription.textContent="Conecte sua instalação do Home Assistant para descobrir os dispositivos da casa.";
      connectionIndicator.classList.add("disconnected");
      deviceCount.textContent="0";renderDeviceGroups([]);return;
    }else{
      connectionTitle.textContent="Home Assistant não está acessível";
      connectionDescription.textContent=status.message||"Verifique o endereço, a rede e a autenticação da integração.";
      connectionIndicator.classList.add("disconnected");
      deviceCount.textContent="—";
      deviceGroups.replaceChildren();const unavailable=document.createElement("div");unavailable.className="device-empty";unavailable.textContent="A conexão precisa ser restabelecida para carregar os dispositivos.";deviceGroups.append(unavailable);return;
    }
    const devicesResponse=await apiFetch("/api/home/devices");
    if(!devicesResponse.ok){
      const error=await devicesResponse.json();throw new Error(error.detail||"Não foi possível carregar os dispositivos.");
    }
    const data=await devicesResponse.json();const devices=Array.isArray(data.devices)?data.devices:[];
    deviceCount.textContent=String(devices.length);renderDeviceGroups(devices);
  }catch(error){
    integrationState.textContent="Erro";
    connectionTitle.textContent="Não foi possível consultar os dispositivos";
    connectionDescription.textContent=error.message||"Tente novamente em instantes.";
    connectionIndicator.classList.add("disconnected");
    deviceCount.textContent="—";
    deviceGroups.replaceChildren();const empty=document.createElement("div");empty.className="device-empty";empty.textContent="A lista de dispositivos não pôde ser carregada.";deviceGroups.append(empty);
  }finally{refreshDevices.disabled=false;refreshDevices.textContent="↻ Atualizar"}
}
showSection("overview");


// Real shopping-list interface backed by the application's SQLite database.
const shoppingForm=document.getElementById("shopping-form");
const shoppingName=document.getElementById("shopping-name");
const shoppingAdd=document.getElementById("shopping-add");
const shoppingPending=document.getElementById("shopping-pending");
const shoppingBought=document.getElementById("shopping-bought");
const shoppingPendingCount=document.getElementById("shopping-pending-count");
const shoppingBoughtCount=document.getElementById("shopping-bought-count");
const refreshShopping=document.getElementById("refresh-shopping");
function renderShoppingItems(target,items,isBought){
  target.replaceChildren();
  if(!items.length){
    const empty=document.createElement("div");empty.className="device-empty";
    empty.textContent=isBought?"Nenhum produto marcado como comprado.":"Sua lista está vazia. Adicione o primeiro produto acima.";
    target.append(empty);return;
  }
  for(const item of items){
    const row=document.createElement("div");row.className="shopping-item"+(isBought?" is-bought":"");
    const name=document.createElement("span");name.textContent=item.name;
    row.append(name);
    if(!isBought){
      const button=document.createElement("button");button.type="button";button.textContent="Marcar comprado";
      button.addEventListener("click",()=>markShoppingBought(item.name,button));row.append(button);
    }else{
      const status=document.createElement("span");status.className="shopping-done";status.textContent="Comprado";row.append(status);
    }
    target.append(row);
  }
}
async function loadShoppingList(){
  refreshShopping.disabled=true;refreshShopping.textContent="Atualizando…";
  try{
    const response=await apiFetch("/api/house/shopping");
    const data=await response.json();if(!response.ok)throw new Error(data.detail||"Não foi possível carregar a lista.");
    const pending=Array.isArray(data.items)?data.items:[];
    const bought=Array.isArray(data.bought)?data.bought:[];
    renderShoppingItems(shoppingPending,pending,false);renderShoppingItems(shoppingBought,bought,true);
    shoppingPendingCount.textContent=pending.length+" itens";
    shoppingBoughtCount.textContent=bought.length+" itens";
  }catch(error){notify(error.message||"Falha ao carregar a lista de compras.");}
  finally{refreshShopping.disabled=false;refreshShopping.textContent="↻ Atualizar"}
}
shoppingForm.addEventListener("submit",async event=>{
  event.preventDefault();const name=shoppingName.value.trim();if(!name)return;
  shoppingAdd.disabled=true;shoppingAdd.textContent="Salvando…";
  try{
    const response=await apiFetch("/api/house/shopping",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({name})});
    const data=await response.json();if(!response.ok)throw new Error(data.detail||"Não foi possível salvar o produto.");
    shoppingName.value="";notify(data.created?"Produto adicionado à lista.":"Esse produto já estava na lista.");await loadShoppingList();
  }catch(error){notify(error.message||"Falha ao adicionar produto.");}
  finally{shoppingAdd.disabled=false;shoppingAdd.textContent="Adicionar";shoppingName.focus()}
});
async function markShoppingBought(name,button){
  button.disabled=true;button.textContent="Salvando…";
  try{
    const response=await apiFetch("/api/house/shopping/"+encodeURIComponent(name)+"/bought",{method:"POST"});
    const data=await response.json();if(!response.ok)throw new Error(data.detail||"Não foi possível atualizar o produto.");
    notify(data.item.name+" marcado como comprado.");await loadShoppingList();
  }catch(error){button.disabled=false;button.textContent="Marcar comprado";notify(error.message||"Falha ao atualizar produto.");}
}
refreshShopping.addEventListener("click",loadShoppingList);
