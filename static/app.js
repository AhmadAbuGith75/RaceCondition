const API = "http://127.0.0.1:5000";

const operation = document.getElementById("operation");
const fromAccount = document.getElementById("fromAccount");
const toAccount = document.getElementById("toAccount");
const toField = document.getElementById("toField");
const amountInput = document.getElementById("amount");

const resultBox = document.getElementById("result");
const historyBody = document.getElementById("historyBody");
const submitBtn = document.getElementById("submitBtn");
const resetBtn = document.getElementById("resetBtn");
const clearHistoryBtn = document.getElementById("clearHistory");

let history = [];
let busy = false;

const typeLabels = {
    deposit: "إيداع",
    withdraw: "سحب",
    transfer: "تحويل"
};

function showResult(message, success) {
    resultBox.hidden = false;
    resultBox.className = success ? "result success" : "result error";
    resultBox.textContent = message;
}

async function loadBalances() {
    try {
        for (const id of ["1001", "1002"]) {
            const response = await fetch(`${API}/balance/${id}`);
            if (!response.ok) {
                throw new Error("فشل جلب الرصيد");
            }

            const data = await response.json();
            document.getElementById(`balance${id}`).textContent =
                `${data.balance.toLocaleString()} دينار أردني`;
        }

        document.getElementById("serverStatus").textContent = "متصل";
    } catch (error) {
        document.getElementById("serverStatus").textContent = "غير متصل";
        console.error(error);
    }
}

async function loadHistory() {
    try {
        const response = await fetch(`${API}/history`);
        if (!response.ok) {
            throw new Error("فشل جلب السجل");
        }

        const data = await response.json();
        history = Array.isArray(data.history) ? data.history : [];
        renderHistory();
    } catch (error) {
        console.error(error);
    }
}

operation.addEventListener("change", () => {
    toField.hidden = operation.value !== "transfer";
});

function renderHistory() {
    historyBody.replaceChildren();

    if (history.length === 0) {
        const row = document.createElement("tr");
        const cell = document.createElement("td");

        cell.colSpan = 5;
        cell.className = "empty";
        cell.textContent = "لا توجد معاملات حتى الآن.";

        row.appendChild(cell);
        historyBody.appendChild(row);
        return;
    }

    for (const item of history) {
        const row = document.createElement("tr");

        const values = [
            typeLabels[item.type] || item.type,
            item.account,
            `${item.amount} دينار أردني`,
            item.success ? "ناجحة" : "فاشلة",
            item.time
        ];

        values.forEach((value, index) => {
            const cell = document.createElement("td");
            cell.textContent = value;

            if (index === 3) {
                cell.className = item.success ? "status-success" : "status-failed";
            }

            row.appendChild(cell);
        });

        historyBody.appendChild(row);
    }
}

async function executeTransaction() {
    if (busy) return;

    const type = operation.value;
    const account = fromAccount.value;
    const amount = Number(amountInput.value);

    if (!Number.isSafeInteger(amount) || amount <= 0) {
        showResult("يرجى إدخال مبلغ صحيح أكبر من صفر.", false);
        return;
    }

    let endpoint;
    let payload;

    switch (type) {
        case "deposit":
            endpoint = "/deposit";
            payload = { account_id: account, amount };
            break;

        case "withdraw":
            endpoint = "/withdraw";
            payload = { account_id: account, amount };
            break;

        case "transfer": {
            const receiver = toAccount.value;
            if (account === receiver) {
                showResult("يرجى اختيار حسابين مختلفين.", false);
                return;
            }
            endpoint = "/transfer";
            payload = { from: account, to: receiver, amount };
            break;
        }
    }

    busy = true;
    submitBtn.disabled = true;
    submitBtn.textContent = "جارٍ التنفيذ...";

    try {
        const response = await fetch(API + endpoint, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(payload)
        });

        const data = await response.json();

        if (!response.ok) {
            showResult(data.error || "فشلت المعاملة.", false);
        } else {
            showResult(data.message || "تمت المعاملة بنجاح.", true);
        }

        await loadBalances();
        await loadHistory();
    } catch (error) {
        showResult("تعذر الاتصال بخادم البنك.", false);
        console.error(error);
    } finally {
        busy = false;
        submitBtn.disabled = false;
        submitBtn.textContent = "تنفيذ المعاملة";
    }
}

async function resetBank() {
    try {
        const response = await fetch(API + "/reset", {
            method: "POST"
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "فشلت إعادة الضبط");
        }

        showResult(data.message || "تمت إعادة الضبط بنجاح.", true);
        await loadBalances();
        await loadHistory();
    } catch (error) {
        showResult("تعذر إعادة ضبط البنك.", false);
        console.error(error);
    }
}

submitBtn.addEventListener("click", executeTransaction);

resetBtn.addEventListener("click", resetBank);

clearHistoryBtn.addEventListener("click", () => {
    history = [];
    renderHistory();
});

loadBalances();
loadHistory();
setInterval(() => {
    loadBalances();
    loadHistory();
}, 2000);