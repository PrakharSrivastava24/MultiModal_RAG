const currstatus = document.getElementsByClassName("status")[0];
const runbtn = document.querySelector('.runbtn');
const chat = document.querySelector('#responseText');
const querybox = document.querySelector(".query-box");
const responsebox = document.querySelector(".response");
const dropZone = document.getElementById("dropzone");
const filesgivenbox = document.querySelector(".filesgivenbox");
const filestatus = document.querySelector(".filestatus");
  
function updateStatus() 
{
    if (navigator.onLine) {
        currstatus.innerText = '● Online'
        currstatus.style.color='#22d3ee'
    } else {
        currstatus.innerText = '● Offline';
        currstatus.style.color = 'red';
    }
}
window.addEventListener('offline', updateStatus)
window.addEventListener('online', updateStatus)


window.addEventListener('DOMContentLoaded',()=>{
  dropZone.style.display = 'none'
})

function loadsidebar(cid,chatname)
{
  const menu =  document.querySelector('.allchats')
  const untitledchat = document.createElement('div')
  untitledchat.className = 'sidebaritem'
  untitledchat.dataset.chatid = cid
  untitledchat.innerHTML = `<input class="rename-input" value="${chatname}" readonly>
          <button class="sidebaritembtn"><svg xmlns="http://www.w3.org/2000/svg" height="24px" viewBox="0 -960 960 960" width="24px" fill="#FFFFFF"><path d="M240-400q-33 0-56.5-23.5T160-480q0-33 23.5-56.5T240-560q33 0 56.5 23.5T320-480q0 33-23.5 56.5T240-400Zm240 0q-33 0-56.5-23.5T400-480q0-33 23.5-56.5T480-560q33 0 56.5 23.5T560-480q0 33-23.5 56.5T480-400Zm240 0q-33 0-56.5-23.5T640-480q0-33 23.5-56.5T720-560q33 0 56.5 23.5T800-480q0 33-23.5 56.5T720-400Z"/></svg></button>`
  menu.prepend(untitledchat)
}

import { ChatSession,browselistener,confirmandupload,UI_STATE } from "./uploadfilescript.js";
const sessions = {};
async function loadsideabaritem(sidebaritem) {
    document.querySelector('.intrologo').style.display = 'none';
    const chat_id = Number(sidebaritem.dataset.chatid);

    if (UI_STATE.currentActiveId && sessions[UI_STATE.currentActiveId]) {
        sessions[UI_STATE.currentActiveId].cleanup();
    }

    UI_STATE.currentActiveId = chat_id;

    if (!sessions[chat_id]) {
        sessions[chat_id] = new ChatSession(chat_id);
    }
    const currentSession = sessions[chat_id];

    const res = await fetch(`http://127.0.0.1:8000/messagefetch/${chat_id}`);
    if (!res.ok) return alert("Chat not loaded!");
    
    const data = await res.json();
   
    if (data.embedding === true) {
        currentSession.status = 'finished';
    } else if (currentSession.status === 'finished') {
        currentSession.status = 'idle';
    }

    currentSession.init();
    currentSession.renderFiles()

    if (currentSession.status !== 'finished') {
        loadbrowsewindow(chat_id); 
    } else {
        document.querySelector('#responseText').innerHTML = '';
        const chatContainer = document.querySelector('.chat'); 
        chatContainer.innerHTML = ''; 
        console.log(data.messages)
        if (data.messages && data.messages.length > 0) {
            data.messages.forEach(dt => {
                const msgDiv = document.createElement("div");
                msgDiv.className = dt.sender === "User" ? "msg user visible" : "msg ai visible";
                msgDiv.innerHTML = dt.sender === "User" ? dt.content : marked.parse(dt.content);
                chatContainer.appendChild(msgDiv);
            });
        }
    }
}

function loadbrowsewindow(chat_id) {
    if (!sessions[chat_id]) {
        sessions[chat_id] = new ChatSession(chat_id);
    }
    const currentSession = sessions[chat_id];

    const chatContainer = document.querySelector('.chat'); 
    if (chatContainer) chatContainer.innerHTML = '';
    document.querySelector('#responseText').innerHTML = '';

    const fileInput = document.getElementById('fileInput');
    if (fileInput) fileInput.value = ""; 

    currentSession.init(); 
    currentSession.renderFiles();

    browselistener(currentSession, () => {
        currentSession.renderFiles();
    }, currentSession.controller.signal);

    const confirmBtn = document.getElementById("confirmBtn");
    
    confirmBtn.onclick = null; 
    
    confirmBtn.onclick = () => {
        if (currentSession.status === 'uploading' || currentSession.status === 'idle') {
            confirmandupload(currentSession);
        }
    };
}


window.addEventListener('load', async() => {
  const res = await fetch('http://127.0.0.1:8000/loadchat',{
    method : "GET",
     headers: {"Content-Type": "application/json"}
  })

  if(!res.ok)
  {
    alert("Failed to load chats")
    return
  }
  const data = await res.json()
  for(const chats of data)
  {
    loadsidebar(chats.id,chats.chatname)
  }
})


const textarea = document.querySelector('.textarea-wrapper textarea');
textarea.addEventListener('input', () => {
  textarea.style.height = 'auto';
  textarea.style.height = textarea.scrollHeight + 'px';
})

runbtn.addEventListener("click", sendQuery);
textarea.addEventListener("keydown", e => {
  if (e.key === "Enter" && !e.shiftKey) 
  {
    e.preventDefault();
    if(runbtn.disabled !== true)
        sendQuery()
  }
})

async function sendQuery() {
  const query = textarea.value.trim();
  if (!query) return;

  runbtn.disabled = true;
  
  const userMsg = document.createElement("div");
  userMsg.className = "msg user visible"; 
  userMsg.textContent = query;
  chat.appendChild(userMsg);

  const aiMsg = document.createElement("div");
  aiMsg.className = "msg ai visible"; 
aiMsg.innerHTML = `
  <div class="msgloading">
    <span></span><span></span><span></span>
  </div>
`;  const loader = document.querySelector('.msgloading')
  chat.appendChild(aiMsg);
  textarea.value = "";
  textarea.style.height = "auto";
  scrollChat();
  try {
    const activeItem = document.querySelector('.sidebaritem.active');
    const chatId = activeItem.dataset.chatid;

    const res = await fetch("http://127.0.0.1:8000/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: query, id: chatId })
    });

    if (!res.ok) throw new Error("Server error");

    const data = await res.json();
    if(loader){
        loader.remove()
  }
    aiMsg.innerHTML = marked.parse(data.AI);
    
    requestAnimationFrame(() => {
      requestAnimationFrame(() => {
        scrollChat();
      });
    });

  } catch (err) {
    aiMsg.innerHTML = "<em>Error: Could not fetch response.</em>";
if(loader){
        loader.remove()   
      }
      console.error(err);
  } finally {
    runbtn.disabled = false;
  }
}

function scrollChat() 
{
  const container = document.querySelector(".response");
  container.scrollTop = container.scrollHeight;
}
const mql = window.matchMedia('(max-width: 768px)');
const mobbar = document.getElementById("mobbar");
const sidebar = document.querySelector(".sidebar");
function handleMobileChange(e) {
    let existingButton = document.getElementById("dynamic-menu-btn");    
    if (e.matches) {
        if (!existingButton && mobbar) {
            const button = document.createElement("button");
            button.id = "dynamic-menu-btn";
            button.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" height="24px" viewBox="0 -960 960 960" width="24px" fill="#FFFFFF"><path d="M120-240v-80h720v80H120Zm0-200v-80h720v80H120Zm0-200v-80h720v80H120Z"/></svg>`;

            mobbar.prepend(button);

            button.addEventListener("click", (event) => {
                event.stopPropagation();
                sidebar.classList.toggle("open");
                uplbtn.disabled=true
            });
        }
    } else {
        if (existingButton) {
            existingButton.remove();
            sidebar.classList.remove("open");
        }
    }
}

document.querySelector('.menu').addEventListener('click', (e) => {
  const sidebaritembtn = e.target.closest('.sidebaritembtn')
  const sidebaritem = e.target.closest('.sidebaritem')
   if(!sidebaritembtn && !sidebaritem)
      return
   else if(sidebaritembtn)
      popupwindow(e,sidebaritembtn)
   else
      {
        document.querySelector('.sidebaritem.active')?.classList.remove('active')
        sidebaritem.classList.add('active')
        loadsideabaritem(sidebaritem)
      }
  })


function popupwindow(e,sidebaritembtn)
  {
  const sidebaritem = sidebaritembtn.closest('.sidebaritem')
  e.stopPropagation();
  sidebaritem.classList.add('selected')
  let popup = document.querySelector('.popup')
  if (popup) 
  {
    popup.remove();
    return;
  }
  const rect = sidebaritembtn.getBoundingClientRect();
  popup = document.createElement('nav');
  popup.className = 'popup';
  popup._sidebaritem = sidebaritem
  popup.innerHTML = `
 <div class="popupitem rename">
      <span>Rename</span>
      <svg xmlns="http://www.w3.org/2000/svg" height="20px" viewBox="0 -960 960 960" width="20px" fill="#FFFFFF"><path d="M200-200h57l391-391-57-57-391 391v57Zm-80 80v-170l528-527q12-11 26.5-17t30.5-6q16 0 31 6t26 18l55 56q12 11 17.5 26t5.5 30q0 16-5.5 30.5T817-647L290-120H120Zm640-584-56-56 56 56Zm-141 85-28-29 57 57-29-28Z"/></svg>
    </div>
 <div class="popupitem delete">
    <span>Delete</span>
    <svg xmlns="http://www.w3.org/2000/svg" height="24px" viewBox="0 -960 960 960" width="24px" fill="rgb(255,83,83)"><path d="M280-120q-33 0-56.5-23.5T200-200v-520h-40v-80h200v-40h240v40h200v80h-40v520q0 33-23.5 56.5T680-120H280Zm400-600H280v520h400v-520ZM360-280h80v-360h-80v360Zm160 0h80v-360h-80v360ZM280-720v520-520Z"/></svg>
    </div>
  `;
  popup.style.cssText = `
    position: fixed;
    visibility:hidden;
    background: #303030;
    padding: 6px 10px;
    border-radius: 10px;
    box-shadow: 0 10px 30px rgba(0,0,0,0.35);
    z-index: 9999;
    min-width: 140px;
  `
  document.body.appendChild(popup)
  const popupHeight = popup.offsetHeight
  const gap = 6
  const viewportHeight = window.innerHeight
  let top
if (rect.bottom + popupHeight + gap > viewportHeight) {
  top = rect.top - popupHeight - gap
} else {
  top = rect.bottom + gap
}
popup.style.top = `${Math.max(8, top)}px`
popup.style.left = `${rect.left - 1}px`
popup.style.visibility = 'visible'

  popup.querySelector('.popupitem.rename').addEventListener('click', (e) => {
  e.stopPropagation()
  const sidebarItem = popup._sidebaritem;
  if (!sidebarItem) return;

  const input = sidebarItem.querySelector('.rename-input');
  if (!input) return;

  popup.remove();
  input.dataset.prevValue = input.value;
  input.removeAttribute('readonly')
  input.style.pointerEvents = 'auto';
  input.focus();
  input.select();
  input.style.cursor = 'text';
});

  popup.querySelector('.popupitem.delete').addEventListener('click', async () => 
  {
    const chatDiv = popup._sidebaritem
    chatDiv.classList.remove('selected')
    const res = await fetch('http://127.0.0.1:8000/deletechat', {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({"id":Number(chatDiv.dataset.chatid)})
                })
    const data = await res.json()
    if(data.delete === true)
    {
      sessions.chatDiv?.removeAttribute('data-chatid')
      if(chatDiv.classList.contains("active"))
      {
        document.querySelector('.intrologo').style.display = 'flex'
        filesgivenbox.style.display ='none'
        querybox.style.display = 'none'
        responsebox.style.display = 'none'
        filestatus.style.display = 'none'
        dropZone.style.display ='none'
      }
      chatDiv.remove()
    }
    else
      alert("Failed to delete!")
  })
  document.addEventListener('click', (e) => {
  popup?.remove()
  popup._sidebaritem.classList.remove('selected')
  if (e.target.closest('.popupitem.rename')) return;

  const activeInput = document.querySelector('.rename-input:not([readonly])')
  if (!activeInput) return;
  renamechat(activeInput);
  activeInput.style.cursor = 'pointer';
  activeInput.readOnly = true; 
  })
  }

async function renamechat(input) {
  const newName = input.value.trim();
  const oldName = input.dataset.prevValue;

  if (!newName) {
    input.value = oldName;
    return;
  }

  const sidebarItem = input.closest('.sidebaritem');
  if (!sidebarItem) {
    console.error('No sidebaritem found');
    input.value = oldName;
    return;
  }

  const chatId = Number(sidebarItem.dataset.chatid);
  try {
    const res = await fetch('http://127.0.0.1:8000/renamechat', {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        id: chatId,
        chatname: newName
      })
    });

    if (!res.ok) throw new Error(`HTTP ${res.status}`);

    const data = await res.json();
    if (!data.rename) {
      input.value = oldName;
    }
  } catch (err) {
    console.error('Rename failed:', err);
    input.value = oldName;
  }
}

document.querySelector('.newchat').addEventListener('click',async()=>{
  const res = await fetch("http://127.0.0.1:8000/createnewchat", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ chat_name: "Untitled Chat" })
})
  const data = await res.json()
  loadsidebar(data.id,"Untitled Chat")
})

document.addEventListener('click', (e) => {
    const menuBtn = document.getElementById("dynamic-menu-btn"); 
    if (sidebar.classList.contains("open")) {
        if (!sidebar.contains(e.target) && (!menuBtn || !menuBtn.contains(e.target))) {
            sidebar.classList.remove("open");
                        uplbtn.disabled=false
        }
    }
})

handleMobileChange(mql);
mql.addEventListener('change', handleMobileChange);
