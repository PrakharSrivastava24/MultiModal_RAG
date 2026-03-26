export const UI_STATE = {
    currentActiveId: null,
    hasfiles: false
};

export function browselistener(session, update, signal) {
    const fileInput = document.getElementById('fileInput');
    const uplbtn = document.getElementById('uplbtn');
    const dropZone = document.getElementById("dropzone");
    const cfnbtn = document.getElementById('confirmBtn');
    uplbtn.addEventListener("click", () => fileInput.click(), { signal });

    fileInput.addEventListener('change', () => {
        session.filesArray.push(...Array.from(fileInput.files));
        session.status = 'uploading';
        session.renderFiles();
        update();
        session.init();
    }, { signal });

    const dragEvents = ['dragenter', 'dragover', 'dragleave', 'drop'];

    dragEvents.forEach(eventName => {
        dropZone.addEventListener(eventName, e => {
            e.preventDefault();
            e.stopPropagation();
        }, { signal });
    });

    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => {
            dropZone.classList.add('dragover');
        }, { signal });
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => {
            dropZone.classList.remove('dragover');
        }, { signal });
    });

    dropZone.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        if (dt.files && dt.files.length > 0) {
            session.filesArray.push(...Array.from(dt.files));
            session.status = 'uploading';
            session.renderFiles();
            update();
            session.init();
        }
    }, { signal });
}


function waitforupload(session) {
    const btn = document.getElementById("confirmBtn");

    session.status = 'uploading';
    session.init();

    return new Promise((resolve, reject) => {

        const handler = () => {
            if (!session.filesArray || session.filesArray.length === 0) {
                reject("No files selected");
                return;
            }
            resolve([...session.filesArray]);
        };

        btn.addEventListener("click", handler, { once: true });
    });
}

export async function confirmandupload(session) {
    const cfnbtn = document.getElementById('confirmBtn');
    const chatId = session.chatId;

    try {
        const files = [...session.filesArray];
        if (files.length === 0) return alert("No files selected");

        session.status = 'processing';
        
        if (UI_STATE.currentActiveId === chatId) {
            session.init();
            cfnbtn.disabled = true;
        }

        const formData = new FormData();
        files.forEach(file => formData.append("files", file));
        formData.append("chat_id", chatId);

        const res = await fetch("http://127.0.0.1:8000/upload", {
            method: "POST",
            body: formData,
        });

        const data = await res.json();
        if (data.task_id) {
            pollStatus(data.task_id, session);
        }

    } catch (err) {
        console.error("Upload error:", err);
        session.status = 'idle';
        if (UI_STATE.currentActiveId === chatId) {
            cfnbtn.disabled = false;
            session.init();
        }
    }
}

async function pollStatus(taskId, session) {
    const interval = setInterval(async () => {
        try {
            const res = await fetch(`http://127.0.0.1:8000/task-status/${taskId}`);
            const data = await res.json();

            if (data.status === "done") {
                clearInterval(interval);
                session.status = 'finished';
                session.filesArray = [];
                
                if (UI_STATE.currentActiveId === session.chatId) {
                    session.init();
                    document.getElementById("confirmBtn").disabled = false;
                }
            }
        } catch (err) {
            clearInterval(interval);
            session.status = 'idle';
        }
    }, 5000);
}



export class ChatSession {

    constructor(id) {
        this.chatId = id;
        this.filesArray = [];
        this.status = 'idle';
        this.controller = new AbortController();

        this.querybox = document.querySelector(".query-box");
        this.responsebox = document.querySelector(".response");
        this.dropZone = document.getElementById("dropzone");
        this.filesgivenbox = document.querySelector(".filesgivenbox");
        this.filestatus = document.querySelector(".filestatus");
    }

    cleanup() {
        this.controller.abort();
        this.controller = new AbortController();
    }

    init() {

        const states = {
            'idle': { dz: 'flex', fs: 'none', fgb: this.filesArray.length ? 'flex' : 'none', qb: 'none', rb: 'none' },
            'finished': { dz: 'none', fs: 'none', fgb: 'none', qb: 'flex', rb: 'flex' },
            'uploading': { dz: 'flex', fs: 'none', fgb: this.filesArray.length ? 'flex' : 'none', qb: 'none', rb: 'none' },
            'processing': { dz: 'flex', fs: 'flex', fgb: this.filesArray.length ? 'flex' : 'none', qb: 'none', rb: 'none' }
        };

        const s = states[this.status] || states['idle'];

        this.dropZone.style.display = s.dz;
        this.filestatus.style.display = s.fs;
        this.filesgivenbox.style.display = s.fgb;
        this.querybox.style.display = s.qb;
        this.responsebox.style.display = s.rb;

        if (this.status === 'idle' || this.status === 'uploading') {
             document.getElementById('confirmBtn').disabled = false;
        }

        this.renderFiles();
    }

    renderFiles() {

        if (!this.filesgivenbox) return;

        this.filesgivenbox.innerHTML = "";

        this.filesgivenbox.style.display =
            this.filesArray.length === 0 ? 'none' : 'flex';

        const confirmBtn = document.getElementById("confirmBtn");
        if (confirmBtn) {
            confirmBtn.disabled = this.filesArray.length === 0;
        }

        this.filesArray.forEach((file, index) => {

            const div = document.createElement("div");

            div.style.cssText = `
                width:100%;
                padding:5px;
                background: rgba(255,255,255,0.05);
                display:flex;
                justify-content:space-between;
                border-radius:16px;
                margin-bottom:5px;
            `;

            div.innerHTML = `
                <span>${file.name}</span>
                <button class="close-btn" style="cursor:pointer">✕</button>
            `;

            div.querySelector(".close-btn")
                .addEventListener("click", () => {
                    this.filesArray.splice(index, 1);
                    this.renderFiles();
                });

            this.filesgivenbox.appendChild(div);
        });
    }
}
