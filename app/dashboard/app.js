const form=document.getElementById("chat-form");
const input=document.getElementById("message-input");
const messages=document.getElementById("messages");
const welcome=document.getElementById("welcome");
const sendButton=document.getElementById("send-button");
const toast=document.getElementById("toast");
const sidebar=document.getElementById("sidebar");
let conversationId=localStorage.getItem("home-intelligence-conversation")||null;

function notify(text){toast.textContent=text;toast.classList.add("show");setTimeout(()=>toast.classList.remove("show"),2600)}
function addMessage(role,text){welcome.hidden=true;const row=document.createElement("div");row.className="message "+role;const avatar=document.createElement("div");avatar.className="avatar";avatar.textContent=role==="user"?"Você":"Hi";const bubble=document.createElement("div");bubble.className="bubble";bubble.textContent=text;row.append(avatar,bubble);messages.append(row);row.scrollIntoView({behavior:"smooth",block:"end"});return bubble}
function setBusy(busy){sendButton.disabled=busy;input.disabled=busy;sendButton.textContent=busy?"…":"↑"}
async function sendMessage(text){const message=text.trim();if(!message)return;addMessage("user",message);input.value="";input.style.height="auto";setBusy(true);const pending=addMessage("assistant","Pensando…");
try{const response=await fetch("/api/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message,conversation_id:conversationId})});const data=await response.json();if(!response.ok)throw new Error(data.detail||"Não foi possível enviar a mensagem.");conversationId=data.conversation_id;localStorage.setItem("home-intelligence-conversation",conversationId);pending.textContent=data.reply}
catch(error){pending.textContent=error.message;notify("Não foi possível conectar à IA.")}
finally{setBusy(false);input.focus()}}
form.addEventListener("submit",event=>{event.preventDefault();sendMessage(input.value)});
input.addEventListener("input",()=>{input.style.height="auto";input.style.height=Math.min(input.scrollHeight,140)+"px"});
input.addEventListener("keydown",event=>{if(event.key==="Enter"&&!event.shiftKey){event.preventDefault();form.requestSubmit()}});
document.querySelectorAll(".suggestion").forEach(button=>button.addEventListener("click",()=>sendMessage(button.dataset.prompt)));
document.getElementById("new-chat").addEventListener("click",()=>{conversationId=null;localStorage.removeItem("home-intelligence-conversation");messages.replaceChildren();welcome.hidden=false;sidebar.classList.remove("open");input.focus()});
document.getElementById("mobile-menu").addEventListener("click",()=>sidebar.classList.toggle("open"));
